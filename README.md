# BlueKode — Hustly Showcase & Talent ("Cuộc thi → CV → Tuyển dụng")

> Dự án của **Team BlueKode** tại **HACK@HUSTLY 2026** (Phương án 02 — **Expand**): giữ nguyên luồng thi hiện tại của `hustlyspace`, mở rộng thành **Hustly Showcase & Talent** nhằm biến bài dự thi sinh viên thành **Portfolio / CV xác thực** và **Cổng săn nhân tài B2B**.

---

## 1. Bối cảnh & Vấn đề (Tổng hợp từ bộ tài liệu tìm hiểu)

Qua khảo sát thực tế nền tảng `hustlyspace.com` và đối sánh với mô hình quốc tế **Devpost**, nhóm xác định điểm đứt gãy lớn nhất hiện nay:

- **165+ cuộc thi kết thúc đang bị bỏ phí dữ liệu:** Mục `/projects` tách rời khỏi cuộc thi (chủ yếu là bảng tin lập nhóm dự án phụ gồm 5 loại: Sản phẩm, Tình nguyện, Nghiên cứu, Sáng tạo, Khác). Khi sự kiện kết thúc, toàn bộ bài nộp (PDF, slide, mã nguồn, video) gần như biến mất thay vì trở thành thư viện sản phẩm (**Project Gallery**) chứng minh năng lực thực chiến.
- **Sinh viên:** Làm sản phẩm thật nhưng không chuyển hóa thành bằng chứng xin việc dài hạn; phải tự lưu rời trên Drive/GitHub, gõ lại CV hoặc đăng mạng xã hội nhưng thiếu cơ chế xác thực từ Ban tổ chức (BTC).
- **Doanh nghiệp / Nhà tuyển dụng:** Tốn nhiều thời gian lọc hàng trăm CV tự khai na ná nhau; tài trợ hackathon chỉ đổi được hiển thị logo vài ngày, muốn tiếp cận ứng viên phải xin danh sách Excel/form rời từ BTC.
- **BTC & Nền tảng:** Các mùa thi tách rời khiến khó giữ chân thí sinh sau sự kiện và phải tìm lại nhà tài trợ từng đợt thay vì khai thác kho dữ liệu thí sinh có sẵn.

### Vòng lặp tăng trưởng 3 bên & Định hướng kiếm tiền (theo `02_Expand_Hustlyspace_v2.pdf` & `Founder memo.docx`)

1. **Sinh viên (miễn phí):** Tham gia cuộc thi → lưu sản phẩm & kết quả vào kho thành tích → ghim các mục tiêu biểu kèm huy hiệu xác thực BTC → sinh CV tổng hợp từ dữ liệu đã ghim → bật `Open to Work` (opt-in) để nhận cơ hội việc làm.
2. **Doanh nghiệp & BTC (trả phí B2B):** Đăng ký gói theo tháng (Recruiter SaaS) để tìm, lọc ứng viên theo kỹ năng/thành tích thực chiến và mở khóa hồ sơ trong hạn mức; mở rộng thêm hướng **Sponsored Mini-Challenge (48h–7 ngày)** và **Hustly Mentor Network**.
3. **Chiến lược mở màn (`Ý tưởng quảng bá và tính năng cần thêm_.docx`):** Cho 3–5 doanh nghiệp đầu tiên trải nghiệm miễn phí để đo lường tỷ lệ thí sinh bật công khai hồ sơ, thời gian HR tiết kiệm được và phản hồi thực tế; đồng thời nhấn mạnh quyền kiểm soát ẩn/công khai hồ sơ và xác thực đóng góp cá nhân trong bài thi nhóm.

---

## 2. Cấu trúc kho mã nguồn `BlueKode`

```text
BlueKode/
├── README.md                  # Tài liệu giới thiệu & tóm tắt toàn bộ dự án (file này)
├── AGENTS.md                  # Quy tắc làm việc bắt buộc (plans.md, process.md, QA Gate, GitHub)
├── GEMINI.md                  # Điểm nạp quy tắc cho Gemini, tham chiếu sang AGENTS.md
├── plans.md                   # Kế hoạch thực hiện từng bước & tiêu chí nghiệm thu QA
├── process.md                 # Nhật ký tiến trình, biên bản QA và lịch sử commit
├── hustlyspace-ui/            # Prototype giao diện tĩnh HTML/CSS/JS tái tạo phong cách hustlyspace.com
├── tài liệu tìm hiểu/         # Bộ tài liệu nghiên cứu, đối sánh Devpost, Founder Memo, ảnh chụp & video mẫu
└── contestcv/                 # Ứng dụng web full-stack local "Cuộc thi → CV → Tuyển dụng" (Python + SQLite)
```

### 2.1. Thư mục `hustlyspace-ui/` (Prototype giao diện tĩnh)
Tái hiện hệ thống giao diện của `hustlyspace.com` (màu thương hiệu `#2563EB`, nền gradient `--home-wash`, bố cục 3 cột + ngăn kéo xem nhanh + 3 tab chi tiết) và mô phỏng luồng tương tác Hướng 02 (Expand):
- `index.html`: Khám phá cuộc thi, bộ lọc trạng thái/danh mục/đối tượng, thanh tìm kiếm và slide-over drawer xem nhanh.
- `showcase.html`: Thư viện Hustly Showcase hợp nhất bài nộp & `/projects`, 3 chế độ xem (Lưới / Chi tiết / Thu gọn), bộ lọc `is:winner` / `has:demo`, modal mô phỏng AI tự điền từ link GitHub/Slide.
- `project-detail.html`: Trang chi tiết dự án 3 tab (`Chi tiết`, `Dòng thời gian`, `Đội nhóm`) kèm AI Coach & khung tóm tắt 5 điểm cần chú ý cho Mentor.
- `portfolio.html`: Hồ sơ năng lực sinh viên ghim 4 dự án tiêu biểu, công tắc `Open to Work` và hộp thư lời mời phỏng vấn opt-in.
- `recruiter.html`: Cổng Nhà tuyển dụng B2B với tìm kiếm tiếng Việt, bộ lọc xác thực, modal mời phỏng vấn opt-in và tab Sponsored Mini-Challenge.
- `css/styles.css`, `js/app.js`, `imgs/`: Toàn bộ style, tương tác UI và bộ SVG/icon minh họa.

### 2.2. Thư mục `tài liệu tìm hiểu/` (Nghiên cứu & Khảo sát)
- `02_Expand_Hustlyspace_v2.pdf`: Bản đề xuất chi tiết **Hướng 02 — Expand: Hustly Showcase & Talent**, vòng lặp tăng trưởng 3 bên, 3 dòng doanh thu (Recruiter SaaS B2B, Sponsored Mini-Challenge, Freemium AI Coach) và lộ trình 3 tháng.
- `thamkhaongoai.pdf`: Phân tích đối sánh nền tảng **Devpost** (UI/UX, quản trị cuộc thi, Project Gallery & Portfolio, Devpost for Teams, đánh giá tính khả thi và 3 cơ hội tạo khác biệt).
- `d.huy/Founder memo.docx`: Bản Founder Memo của Team BlueKode trình bày vấn đề, đối tượng chịu ảnh hưởng, giải pháp MVP và vai trò cốt lõi của AI.
- `d.huy/Ý tưởng quảng bá và tính năng cần thêm_.docx`: Chiến lược pilot 3–5 doanh nghiệp đầu tiên và đề xuất tính năng ẩn/công khai hồ sơ, xác thực đóng góp cá nhân.
- `screenshots/`: 9 ảnh chụp màn hình khảo sát giao diện desktop/mobile thực tế của `hustlyspace.com` (trang chủ, đăng nhập, hoạt động BTC, tạo cuộc thi & lỗi validation, danh sách/chi tiết dự án).
- `video mẫu/`: 2 video giới thiệu dài 3 phút (`02_Expand_Hustlyspace_3min.mp4`, `02_Expand_PencilSketch_3min.mp4`).

### 2.3. Thư mục `contestcv/` (Ứng dụng Full-Stack Local — Python + SQLite)
Bản dựng ứng dụng web chạy hoàn toàn trên máy cá nhân (**offline 100%**, không cần Docker, không cần CDN, không cần API key hay tài khoản dịch vụ ngoài), hiện thực hóa trọn vẹn luồng **"Cuộc thi → CV → Tuyển dụng"**:

- **Công nghệ:** Python 3.11+, FastAPI, Uvicorn, SQLAlchemy 2.x (`Mapped[]`), SQLite (`PRAGMA foreign_keys=ON`, sẵn sàng chuyển sang PostgreSQL chỉ bằng chuỗi kết nối), Jinja2, CSS/JS tự viết (responsive + sáng/tối), Argon2, SessionMiddleware + CSRF, `pytest` + `httpx`.
- **Nguyên tắc kiến trúc cốt lõi:**
  1. **SQL/Python tính số liệu, AI chỉ viết lời:** Điểm, thứ hạng, `top_percent`, mức kỹ năng (`MAX`), `evidence_count` tính bằng SQL/Python. Provider `template` mặc định chạy offline; provider `llm` (Anthropic, tùy chọn) qua bộ kiểm tra số liệu nghiêm ngặt và tự động fallback về `template` nếu phát sinh số liệu không có trong payload.
  2. **Kiểm soát quyền riêng tư tập trung (`services/access.py`):** Chỉ mục đã ghim + bio hiển thị công khai tại `/u/{id}`; email/SĐT/trường học và bản CV đầy đủ chỉ mở cho bên mua đã mở khóa khi ứng viên bật `open_to_work`.
  3. **Paywall & Hạn mức gói theo tháng (`services/billing.py`, `services/payments.py`):** Cổng thanh toán giả `FakeProvider` (idempotent theo `provider_ref`), gói Basic/Pro, kiểm tra hết hạn lazy, giới hạn tìm kiếm và mở khóa trong một transaction.
  4. **So khớp việc làm (`services/matching.py`):** Tính điểm phù hợp theo kỹ năng yêu cầu & `min_level`, gợi ý việc làm theo thứ tự giảm dần và cho phép ứng tuyển 1 lần/tin.
- **3 vai trò gọn rõ (bỏ vai trò Ban tổ chức riêng):**
  - **Sinh viên (`candidate`):** Kho thành tích tự động, ghim/bỏ ghim/sắp xếp, bật `open_to_work`, sinh & xem lịch sử phiên bản CV, xem ai đã mở khóa hồ sơ, xem gợi ý việc làm & ứng tuyển.
  - **Doanh nghiệp (`recruiter`):** Đăng ký gói theo tháng (Basic/Pro), tìm/lọc/sắp xếp hồ sơ `open_to_work` trên **Hustly Talent (B2B)**, mở khóa trong hạn mức, đăng tin tuyển dụng & quản lý trạng thái ứng viên.
  - **Admin · Thành viên Hustlyspace (`admin`):** Đăng nhập qua cổng nội bộ riêng **`/admin/login`** (tách biệt khỏi `/login`), quản lý toàn bộ cuộc thi (`/admin/contests*`: tạo/sửa, nhập điểm thủ công & import CSV, sản phẩm nhóm, xác thực **Đã xác thực bởi Hustlyspace**) cùng quản trị tổng quan doanh thu, đăng ký sắp hết hạn 7 ngày và cấu hình giá/hạn mức gói (`/admin`).

---

## 3. Khởi chạy nhanh

- **Xem prototype giao diện tĩnh:** Mở trực tiếp `hustlyspace-ui/index.html` trên trình duyệt.
- **Chạy ứng dụng full-stack `contestcv`:**
  - Windows: chạy `contestcv\run.bat`
  - macOS / Linux: chạy `bash contestcv/run.sh`
  - Truy cập `http://127.0.0.1:8000` (chi tiết cài đặt, tài khoản demo và cấu hình LLM tùy chọn xem tại `contestcv/README.md`).
