# DECISIONS.md — Các Quyết Định Thiết Kế Tự Chọn

Tài liệu này ghi nhận các quyết định kỹ thuật và nghiệp vụ đơn giản, nhất quán được lựa chọn trong bản demo local **ContestCV**.

---

## 1. Cơ sở dữ liệu & Di chuyển sang PostgreSQL
- **Khởi tạo bảng:** Bản demo gọi `Base.metadata.create_all()` lúc khởi động (`lifespan` trong `app/main.py`) để chạy ngay 1 lệnh không cần bước migrate. Ở bản production thật sẽ dùng **Alembic** để quản lý migration theo phiên bản.
- **SQLite PRAGMA:** Sự kiện `connect` trong `app/db.py` tự động bật `PRAGMA foreign_keys=ON` cho mọi kết nối SQLite, và tự bỏ qua khi `DATABASE_URL` là PostgreSQL.
- **Partial Unique Index tương thích 2 hệ QTCSDL:** Ràng buộc mỗi bên mua tối đa một subscription `active` được khai báo bằng `Index(..., unique=True, sqlite_where=text("status = 'active'"), postgresql_where=text("status = 'active'"))`, hoạt động đồng nhất trên cả SQLite 3.8+ và PostgreSQL.
- **Tương thích Windows Application Control:** SQLAlchemy Cython extension (`_util_cy.pyd`) có thể bị chính sách Windows Application Control chặn trong `.venv` cục bộ. Dự án đặt mặc định `SQLALCHEMY_DISABLE_CYEXTENSION=1` trong `app/__init__.py`, `tests/conftest.py`, `scripts/seed.py`, `run.bat` và `run.sh` để chạy ổn định ở chế độ pure-Python.
- **Mốc thời gian:** Lưu `DateTime` UTC naive (`utcnow()`) thống nhất để truy vấn so sánh ngày/kỳ và gom nhóm doanh thu theo tháng (`YYYY-MM`) hoạt động giống hệt nhau giữa SQLite và PostgreSQL.

## 2. Gói theo tháng, Thanh toán & Quyền mở khóa
- **Cổng thanh toán (`services/payments.py`):** Thiết kế interface trừu tượng `PaymentProvider` (`create_charge`, `confirm`) với bản cài đặt mặc định `FakeProvider` (luôn thành công trừ khi `FAKE_PAYMENT_FAIL=1`). Ở bản production thật chỉ cần thay `FakeProvider` bằng adapter **VNPay / MoMo / Stripe** mà không cần sửa logic nghiệp vụ trong `services/billing.py`. Hệ thống tuyệt đối không thu thập hoặc lưu số thẻ/tài khoản thanh toán.
- **Nâng cấp gói:** Có hiệu lực **ngay lập tức** kể từ thời điểm thanh toán thành công — gói cũ được đánh dấu `canceled`, tạo subscription mới bắt đầu từ `now` với thời hạn `period_days` đầy đủ, không tính chênh lệch (proration) và không hoàn tiền.
- **Hạ cấp gói:** Lưu gói mục tiêu vào cột `subscriptions.pending_plan_id` và **chỉ có hiệu lực từ kỳ tiếp theo** sau khi kỳ hiện tại kết thúc. Hệ thống chặn mọi thao tác hạ cấp giữa kỳ (cả qua `/billing/subscribe` lẫn `/billing/renew`) để đảm bảo bên mua giữ đủ quyền lợi đã trả tiền đến hết kỳ.
- **Hết hạn lazy:** Không chạy background cron; hàm `access.get_active_subscription()` tự kiểm tra `now >= current_period_end` mỗi khi truy cập (và trên trang `/admin`) để chuyển `status = 'expired'`.
- **Quyền xem hồ sơ đã mở khóa sau khi hết hạn gói:** Hồ sơ đã mở khóa vẫn xem lại được tại `/buyer/unlocked` và `/buyer/unlocked/{id}` ngay cả khi gói dịch vụ đã hết hạn (thông tin liên hệ đã chia sẻ không bị thu hồi). Bên mua chỉ cần gói còn hạn để tìm kiếm (`/buyer/search`) hoặc mở khóa thêm hồ sơ mới. Tuy nhiên, nếu chính sinh viên chủ động tắt `open_to_work`, `access.can_view_contact()` sẽ tôn trọng nguyên tắc quyền riêng tư và tạm ẩn thông tin liên hệ/CV.

## 3. Thống kê kỹ năng, So khớp việc làm & Sinh CV
- **Phạm vi dữ liệu công khai & matching:** Mọi chỉ số trong `skill_stats.py`, `cv_payload.py`, kết quả lọc `/buyer/search` (bao gồm cả tìm kiếm từ khóa `q`) và điểm so khớp việc làm `matching.py` đều chỉ lấy từ **các mục đã ghim** thuộc cuộc thi đã công bố (`status != 'draft'`) và có `allow_public_pin = true`. Điều này bảo đảm dữ liệu công khai, CV và gợi ý việc làm nhất quán 100% và không rò rỉ dữ liệu chưa ghim, bản nháp hay cuộc thi nội bộ.
- **Kiểm tra số liệu đầu ra CV (`validate_cv_numbers`):** Trích xuất mọi token số trong văn bản CV sau khi loại bỏ whitelist hẹp gồm: (1) số thứ tự đầu dòng danh sách (`1. `, `## 2. `), và (2) mẫu số thang điểm `/100` khi có kỹ năng. Mọi con số còn lại bắt buộc phải xuất hiện trong `cv_payload`. Nếu provider `llm` phát sinh bất kỳ số lạ nào, hệ thống tự động hủy kết quả đó và quay về `template` cục bộ, đồng thời ghi đúng `provider = "template"` vào bảng `generated_cvs`.
- **Render CV Markdown an toàn:** Tự viết bộ chuyển đổi Markdown nhẹ (`render_safe_markdown`) chỉ hỗ trợ tiêu đề (`#`, `##`, `###`), danh sách (`-`, `*`), đoạn văn, chữ đậm (`**...**`) và liên kết `http://`/`https://` hợp lệ, luôn chạy `html.escape()` trước tiên để chống XSS mà không cần thư viện Markdown ngoài hay JS từ CDN.

## 4. Giao diện & Vận hành Demo
- **100% Offline:** Toàn bộ CSS (`app/static/style.css`), JS (`app/static/app.js`), font `Be Vietnam Pro` & `Plus Jakarta Sans` (`.woff2`) và logo được đóng gói cục bộ, hỗ trợ sáng/tối theo `prefers-color-scheme` + `localStorage("cv-theme")`, responsive cho màn hình nhỏ và không gọi bất kỳ CDN nào.
- **Phân trang tìm kiếm:** Đặt cố định `PAGE_SIZE = 6` ứng viên/trang tại `/buyer/search` để dễ kiểm chứng phân trang với tập dữ liệu mẫu.
- **Mô hình 3 vai trò & Tách cổng đăng nhập nội bộ:** Hệ thống loại bỏ vai trò `organizer` (Ban tổ chức) và chuẩn hóa thành đúng 3 vai trò: `candidate` (Sinh viên), `recruiter` (Doanh nghiệp), và `admin` (thành viên quản trị Hustlyspace — phụ trách toàn bộ quản lý cuộc thi `/admin/contests*`, xác thực kết quả và quản trị doanh thu/gói `/admin`). Cổng tự đăng ký `/register` và đăng nhập công khai `/login` chỉ phục vụ `candidate` và `recruiter`; thành viên Hustlyspace (`admin`) đăng nhập qua cổng nội bộ riêng `/admin/login` (alias `/hustly/login`), có xoay vòng CSRF token khi chuyển phiên và bảo vệ open-redirect chặt chẽ.
