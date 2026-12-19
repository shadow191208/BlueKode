# RECRUITER_PORTAL_CHANGELOG.md — Nhật Ký Nâng Cấp BlueKode Recruiter Portal

> **Ngày hoàn thành:** 2026-12-19  
> **Phạm vi:** Nâng cấp toàn diện Cổng Nhà tuyển dụng trực tiếp trên ứng dụng full-stack `contestcv/` (FastAPI + SQLAlchemy 2.x + SQLite + Jinja2 + Vanilla CSS/JS offline), giữ nguyên bản sắc Hustlyspace/BlueKode và 100% tương thích ngược với toàn bộ route, quyền riêng tư và test hiện có.

---

## 1. Kiến trúc & Dữ liệu mới

- **`contestcv/app/models/recruiter.py`** *(tạo mới)*:
  - Bảng `recruiter_shortlists` (`ShortlistEntry`): lưu ứng viên theo từng nhà tuyển dụng (unique `(recruiter_id, candidate_id)`), gắn `job_posting_id` tùy chọn, `role_label`, trạng thái pipeline (`discovered`, `shortlisted`, `contacted`, `interviewing`, `hired`, `rejected`) và `notes` nội bộ.
  - Bảng `interview_invitations` (`InterviewInvitation`): lưu lời mời phỏng vấn (ứng viên, vị trí, tin tuyển dụng liên kết, thời gian đề xuất, lời nhắn, trạng thái `pending` / `accepted` / `declined` / `cancelled`).
- **`contestcv/app/services/skill_stats.py`** *(mở rộng)*:
  - Thêm `get_pinned_submissions()` trích xuất danh sách dự án/sản phẩm đã ghim (chỉ từ cuộc thi `allow_public_pin=True` và `status != 'draft'`), kèm vai trò cá nhân (`role_text`), quy mô nhóm (`team_size`), chỉ báo `is_github` & `has_demo`, kỹ năng liên quan và trạng thái xác thực.
  - Thêm `get_pinned_skill_evidence()` xây dựng chuỗi **`Skill → Contest / Project → Evidence`** và phân biệt rõ cấp xác thực **`Organizer-verified`** (Hustlyspace/BTC xác thực) vs **`Evidence-backed`** (có kết quả cuộc thi/sản phẩm đi kèm).
- **`contestcv/scripts/seed.py`** *(cập nhật)*:
  - Bổ sung dữ liệu demo cho `ShortlistEntry` (3 ứng viên ở các giai đoạn `interviewing`, `shortlisted`, `discovered`) và `InterviewInvitation` (2 lời mời ở trạng thái `pending` và `accepted`) cho tài khoản `recruiter@hustlyspace.local` (TechCorp Vietnam).

---

## 2. Giao diện & Hệ thống Thiết kế (Design System)

- **`contestcv/app/templates/buyer/_layout.html`** *(tạo mới)*:
  - Khung làm việc B2B SaaS thống nhất cho toàn bộ Recruiter Portal: **Sidebar Navigation** cố định trên Desktop (có badge đếm live cho Shortlist, Đã mở khóa, Phỏng vấn đang chờ, Tin tuyển dụng và thanh tiến trình hạn mức gói kỳ hiện tại), tự chuyển sang thanh điều hướng gọn gàng trên Tablet/Mobile.
  - Hai modal tái sử dụng dùng chung toàn cổng (không dùng `alert()`/`confirm()`):
    - `#unlockConfirmModal`: xác nhận mở khóa hồ sơ, hiển thị rõ số lượt còn lại (`remaining/quota`) và quyền lợi sau khi mở khóa.
    - `#inviteInterviewModal`: gửi lời mời phỏng vấn trực tiếp từ Evidence Viewer, Shortlist hoặc trang hồ sơ đã mở khóa.
- **`contestcv/app/static/style.css` & `contestcv/app/static/app.js`** *(mở rộng)*:
  - Chuẩn hóa các class `.rp-*` (`.rp-shell`, `.rp-sidebar`, `.rp-kpi-grid`, `.rp-cand-card`, `.rp-evidence-chain`, `.rp-stage-bar`, `.rp-shortlist-editor`, `.modal-backdrop` / `.modal-dialog`, `.rp-filter-drawer`) dùng 100% biến màu Light/Dark hiện có, đảm bảo không horizontal overflow ở Desktop/Tablet/Mobile.

---

## 3. Các màn hình & tính năng đã nâng cấp

1. **Overview (`/dashboard` cho recruiter & `/buyer/overview`):**
   - Header chào mừng + thông tin doanh nghiệp + định vị *"Discover talent through what they've actually built."*
   - 5 thẻ KPI tính bằng SQL thật: Ứng viên Open to Work, Đã lưu Shortlist, Đã mở khóa/Liên hệ, Lời mời phỏng vấn (kèm số đang chờ), Hạn mức mở khóa kỳ này (kèm thanh tiến trình).
   - Danh sách Ứng viên nổi bật gần đây (tuân thủ paywall server-side `can_search_candidates`), Shortlist gần đây, Lời mời phỏng vấn đang chờ và Tin tuyển dụng đang mở.
2. **Discover Talent (`/buyer/search`):**
   - Thanh tìm kiếm hỗ trợ xóa nhanh (`×`), tìm theo tên, kỹ năng, lĩnh vực, cuộc thi và **tên/mô tả dự án đã ghim**.
   - Bổ sung bộ lọc bằng chứng thật: `has_project`, `has_github`, `has_demo` bên cạnh `verified_only`, `award_filter`, nhiều kỹ năng `AND`/`OR` + `min_level`, lĩnh vực và số cuộc thi tối thiểu.
   - Bổ sung **So khớp theo tin tuyển dụng (`job_id`)** sử dụng thuật toán thật `matching.calculate_match()` để hiển thị `% phù hợp` và sắp xếp theo độ phù hợp (không hiển thị điểm giả khi chưa chọn tin).
   - Thiết kế lại **Candidate Card "5 giây"**: hiển thị dự án tiêu biểu, vai trò, chỉ báo GitHub/Demo, top 4 kỹ năng, nút **☆ Lưu / ★ Đã lưu**, **Xem hồ sơ** (Evidence Viewer) và **Mở khóa** (qua modal xác nhận).
   - Nút bật/tắt **Filter Drawer** trên thiết bị di động.
3. **Candidate Profile / Evidence Viewer (`/buyer/candidates/{id}` & cập nhật `/u/{id}`):**
   - Hiển thị đầy đủ chuỗi **`Skill → Contest / Project → Evidence`** với nhãn **`Organizer-verified`** vs **`Evidence-backed`**.
   - Danh sách **Dự án & Sản phẩm thực tế** (vai trò cá nhân, quy mô nhóm, công nghệ, link GitHub/Demo ngoài) và **Thành tích cuộc thi** (đơn vị tổ chức, ngày, giải thưởng, hạng, Top %).
   - Thanh hành động Recruiter (Lưu Shortlist, Mời phỏng vấn, Sao chép link hồ sơ, Mở khóa liên hệ / Xem CV) + Cột phải cập nhật trạng thái pipeline & ghi chú nội bộ trực tiếp.
   - Bảo vệ tuyệt đối quyền riêng tư: ẩn hoàn toàn `school`, `contact_email`, `contact_phone` và CV cho đến khi mở khóa (`access.can_view_contact()`).
4. **Shortlist & Candidate Comparison (`/buyer/shortlist`, `/buyer/compare`):**
   - Lọc theo 6 trạng thái pipeline (`discovered`, `shortlisted`, `contacted`, `interviewing`, `hired`, `rejected`), tin tuyển dụng và từ khóa ghi chú.
   - Chỉnh sửa trạng thái, gắn tin tuyển dụng và ghi chú nội bộ trực tiếp; tích chọn 2–4 ứng viên để mở bảng **So sánh ứng viên cạnh nhau** (ma trận kỹ năng, dự án, thành tích, tôn trọng ẩn trường học khi chưa mở khóa).
5. **Interview Management (`/buyer/interviews`):**
   - Lọc theo trạng thái (`pending`, `accepted`, `declined`, `cancelled`), modal tạo lời mời phỏng vấn mới, cập nhật/hủy trạng thái lời mời, tự động chuyển trạng thái Shortlist sang `interviewing` nếu ứng viên đã được lưu.
6. **Subscription & Usage (`/billing`):**
   - Đưa vào chung Recruiter Sidebar Workspace, bổ sung thanh tiến trình trực quan cho Monthly Unlock Usage, hiển thị rõ ngày gia hạn/hết hạn và ghi chú minh bạch chế độ mô phỏng `FakeProvider`.

---

## 4. Kiểm thử & Xác nhận chất lượng

- Thêm bộ test tự động **`contestcv/tests/test_recruiter_portal.py`** (4 test cases bao phủ Overview + paywall, Discover Talent evidence filters + project search + job match, Evidence Viewer + privacy boundary, Shortlist CRUD + Comparison + Interview lifecycle + RBAC).
- Kết quả chạy `pytest -v`: **34/34 passed** (bao gồm 30 test cũ + 4 test mới).
- Kiểm thử trực tiếp trên server Uvicorn (`127.0.0.1:8011`): toàn bộ 11 route Recruiter đều trả **HTTP 200**.
