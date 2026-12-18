# hustlyspace-ui — Giao diện HTML giống hustlyspace + Prototype Hustly Showcase & Talent

Thư mục này tái tạo hệ thống giao diện của **hustlyspace.com** (bảng màu `--brand: #2563EB`, nền gradient `--home-wash`, font `Be Vietnam Pro` & `Plus Jakarta Sans`, bố cục 3 cột + ngăn kéo xem nhanh + 3 tab chi tiết dự án) và tích hợp sẵn luồng tương tác của **Hướng 02 — Expand: Hustly Showcase & Talent**.

## Cấu trúc thư mục
- `index.html`: Trang chủ khám phá cuộc thi (bố cục 3 cột, bộ lọc, tìm kiếm, ngăn kéo xem nhanh).
- `showcase.html`: Hustly Showcase (hợp nhất bài nộp cuộc thi & `/projects`, 3 chế độ xem Lưới/Chi tiết/Thu gọn, modal AI tự điền từ link GitHub/Slide).
- `project-detail.html`: Trang chi tiết dự án 3 tab (`Chi tiết`, `Dòng thời gian`, `Đội nhóm`) kèm AI Coach & khung tóm tắt 5 điểm yếu cho Mentor.
- `portfolio.html`: Hồ sơ năng lực sinh viên (ghim 4 dự án WINNER/TOP 8, công tắc `Open to Work`, hộp thư lời mời phỏng vấn opt-in).
- `recruiter.html`: Cổng Nhà tuyển dụng B2B (tìm kiếm tiếng Việt bằng AI, bộ lọc `is:winner` / `has:demo`, modal mời phỏng vấn & Sponsored Mini-Challenge).
- `css/styles.css`: Bộ biến CSS và layout đồng bộ từ hustlyspace.com.
- `js/app.js`: Xử lý lọc, tìm kiếm, chuyển chế độ xem, drawer, modal AI và thông báo toast.
- `imgs/`: Lưu `logo-icon.svg`, `favicon.ico` lấy từ hustlyspace.com cùng bộ icon & ảnh bìa SVG cục bộ (chạy offline 100%).

## Cách mở nhanh
Giải nén file `.zip` và mở trực tiếp `index.html` trên trình duyệt (không cần cài đặt server).
