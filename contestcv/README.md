# hustlyspace (ContestCV) — Nền tảng "Cuộc thi → CV → Tuyển dụng" (Local Demo)

Ứng dụng web chạy hoàn toàn trên máy cá nhân (Python 3.11+ + FastAPI + SQLAlchemy 2.x + SQLite + Jinja2), không cần Internet, không cần CDN, không cần Docker và không cần API key để chạy mặc định.

---

## 1. Tính năng chính

- **Sinh viên (`candidate`) — Miễn phí:**
  - Tự động tập hợp toàn bộ kết quả cuộc thi, sản phẩm thi (hỗ trợ bài nhóm qua `submission_members`) và cuộc thi đã tham gia vào **Kho thành tích** (`/me/vault`).
  - Chủ động **ghim / bỏ ghim / đổi thứ tự** các mục muốn hiển thị công khai tại `/u/{id}` (tự động chặn ghim cuộc thi có `allow_public_pin = false` và ẩn hoàn toàn cuộc thi bản nháp `draft`).
  - Bật/tắt `open_to_work` và chế độ công khai/riêng tư (`visibility`).
  - **Tổng hợp CV** (`/me/cv`) từ bio và các mục đã ghim với số liệu tính bằng SQL (`top_percent`, `level = MAX`, `evidence_count`), lưu lịch sử phiên bản và tự đánh dấu `is_stale` khi hồ sơ thay đổi.
  - Xem danh sách doanh nghiệp đã mở khóa hồ sơ của mình (`/me/unlocks`).
  - Xem **Gợi ý việc làm** (`/me/jobs`) xếp theo % phù hợp kỹ năng, xem kỹ năng còn thiếu và ứng tuyển (1 lần/tin).
- **Doanh nghiệp (`recruiter`):**
  - Đăng ký gói theo tháng (**Basic** / **Pro**) qua cổng thanh toán giả lập (`FakeProvider`).
  - Tìm kiếm & lọc ứng viên `open_to_work` trên cổng **Hustly Talent (B2B)** (`/buyer/search`) theo từ khóa công khai, nhiều kỹ năng (AND/OR + mức tối thiểu), lĩnh vực, số cuộc thi, xác thực Hustlyspace, giải thưởng, sắp xếp và phân trang.
  - Mở khóa hồ sơ trong hạn mức của kỳ hiện tại (idempotent, 1 transaction), xem thông tin liên hệ và bản CV đầy đủ (`/buyer/unlocked/{id}`), giữ quyền xem hồ sơ đã mở ngay cả khi gói hết hạn.
  - Đăng tin tuyển dụng kèm kỹ năng yêu cầu và quản lý trạng thái ứng viên (`/buyer/jobs`).
- **Admin · Thành viên Hustlyspace (`admin`) — Cổng đăng nhập nội bộ riêng `/admin/login`:**
  - Đăng nhập tách biệt tại **`/admin/login`** (hoặc `/hustly/login`). Tài khoản Admin Hustlyspace bị chặn đăng nhập qua cổng công khai `/login`, ngược lại tài khoản Sinh viên/Doanh nghiệp bị chặn `403` tại `/admin/login`.
  - **Quản lý cuộc thi Hustlyspace (`/admin/contests`):** tạo/sửa cuộc thi, nhập kết quả thủ công hoặc **Import CSV** (`candidate_email,score,rank,award,skills` dạng `Python:90;SQL:80`) kèm báo cáo dòng lỗi chi tiết, thêm sản phẩm thi nhóm và cấp huy hiệu **Đã xác thực bởi Hustlyspace**.
  - **Quản trị hệ thống (`/admin`):** xem tổng quan người dùng 3 vai trò, **doanh thu theo tháng** (`SUM(amount_vnd)` của payments `paid`), số đăng ký đang hoạt động theo gói, danh sách đăng ký hết hạn trong 7 ngày tới, và cập nhật giá/hạn mức gói.

---

## 2. Yêu cầu & Cài đặt nhanh (1 lệnh)

Chỉ cần **Python 3.11+** cài sẵn trên máy.

### Windows
```bat
cd contestcv
run.bat
```

### macOS / Linux
```bash
cd contestcv
bash run.sh
```

Script tự động tạo môi trường ảo `.venv`, cài thư viện trong `requirements.txt`, chạy `scripts/seed.py` nếu chưa có `data/app.db`, và khởi động server tại:

**http://127.0.0.1:8000**

---

## 3. Chạy thủ công & Chạy kiểm thử (`pytest`)

```bash
cd contestcv
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Chạy toàn bộ bộ test (dùng SQLite tạm, không đụng data/app.db):
.\.venv\Scripts\python.exe -m pytest -v
```

> Lưu ý: Để reset toàn bộ dữ liệu mẫu về trạng thái ban đầu bất kỳ lúc nào, chạy lại:
> `.\.venv\Scripts\python.exe -m scripts.seed`

---

## 4. Cấu hình tùy chọn (`.env`, LLM Provider, Giả lập lỗi thanh toán, PostgreSQL)

Sao chép `.env.example` thành `.env` để tùy chỉnh:

| Biến môi trường | Mặc định | Ý nghĩa |
|---|---|---|
| `DATABASE_URL` | `sqlite:///data/app.db` | Chuỗi kết nối DB. Đổi sang `postgresql+psycopg://user:pass@host/db` khi chuyển PostgreSQL. |
| `SECRET_KEY` | Khóa dev (có cảnh báo log) | Khóa ký session cookie (`itsdangerous`). |
| `CV_PROVIDER` | `template` | `template` (mặc định, offline 100%) hoặc `llm` (gọi Anthropic Claude). |
| `CV_MODEL` | `claude-3-5-haiku-latest` | Tên model khi bật `CV_PROVIDER=llm`. |
| `ANTHROPIC_API_KEY` | *(rỗng)* | Chỉ cần khi đặt `CV_PROVIDER=llm` (cài thêm `pip install anthropic`). |
| `FAKE_PAYMENT_FAIL` | `0` | Đặt `1` để giả lập cổng thanh toán thất bại khi test. |

**Cơ chế kiểm soát AI khi bật `CV_PROVIDER=llm`:**
Mọi số liệu đều do SQL/Python tính trước và truyền qua `cv_payload`. Sau khi LLM trả về Markdown, hàm `validate_cv_numbers()` kiểm tra mọi con số trong văn bản CV; nếu LLM tự thêm số liệu không có trong payload (hoặc gọi API bị lỗi/timeout), hệ thống tự động hủy kết quả đó và quay về provider `template` cục bộ.

### Giao diện Hustlyspace Sáng/Tối (100% Offline, đồng nhất 3 màn hình chuẩn)
- Hệ thống màu, `--home-wash`, `--hero-wash`, bo góc, bóng đổ, badge trạng thái và bố cục được chuẩn hóa rõ ràng, tương phản cao và đồng nhất trực tiếp trên cả 2 chế độ **Sáng (`:root`)** và **Tối (`html.dark`)**:
  - **Trang chủ & Danh sách cuộc thi (`/`, `/contests`):** Thanh tìm kiếm toàn chiều ngang ở đầu trang, bố cục 3 cột (Bộ lọc checkbox + count pill · Danh sách thẻ cuộc thi thumbnail gọn + badge `Đang mở` góc phải trên + pill đếm ngược + `• hustly verified` · Cột phải `Đang thịnh hành` & `Hạn nộp sắp tới`), kèm ngăn kéo xem nhanh (**Quick-View Drawer**).
  - **Trang hồ sơ công khai (`/u/{id}`):** Cover banner rộng + avatar tròn chồng mép có viền xanh lá khi `Open to Work`, hàng 4 thẻ chỉ số ngang (`Trạng thái`, `Xác thực Hustlyspace`, `Dự án`, `Cuộc thi`), hàng pill kỹ năng nổi bật và bố cục 2 cột (`Dự án` / `Cuộc thi & Thành tích` trái · `GIỚI THIỆU` phải).
  - **Cổng Hustly Talent B2B (`/buyer/search`, `/buyer/unlocked`, `/buyer/jobs`, `/billing`):** Hero pastel tím-xanh kèm pill gói vàng góc phải, khung tìm kiếm nhanh + chip gợi ý kỹ năng, thanh tab gạch chân đồng nhất 4 trang B2B, bộ lọc `TIÊU CHÍ XÁC THỰC` và thẻ ứng viên rộng rãi với 2 nút hành động gọn.
- Font **Be Vietnam Pro** & **Plus Jakarta Sans** (18 file `.woff2`, 288 KB) cùng logo `logo-icon.svg` & `favicon.ico` được đóng gói cục bộ trong `app/static/` — không gọi CDN bên ngoài. Chế độ Sáng/Tối mặc định theo `prefers-color-scheme`, chuyển nhanh bằng nút trên navbar và lưu vào `localStorage("cv-theme")`.

---

## 5. Tài khoản Demo (Mật khẩu chung: `demo1234`)

| Email | Vai trò | Cổng đăng nhập | Ghi chú |
|---|---|---|---|
| `admin@hustlyspace.local` | `admin` | `/admin/login` | Thành viên Hustlyspace Core Team — Quản trị hệ thống & cuộc thi |
| `ops@hustlyspace.local` | `admin` | `/admin/login` | Thành viên Hustlyspace Operations — Điều phối & xác thực cuộc thi |
| `recruiter@hustlyspace.local` | `recruiter` | `/login` | TechCorp Vietnam — Doanh nghiệp gói **Pro** đang hoạt động, đã mở khóa `sv1` |
| `hr@finnova.local` | `recruiter` | `/login` | FinNova Labs — Doanh nghiệp gói **Basic** sắp hết hạn (còn 3 ngày) |
| `talent@nexgen.local` | `recruiter` | `/login` | NexGen Studio — Doanh nghiệp **chưa đăng ký gói** (dùng để thử Paywall) |
| `sv1@hustlyspace.local` | `candidate` | `/login` | Nguyễn Minh Nhật — `open_to_work`, đã ghim bài & có CV v1 |
| `sv2@hustlyspace.local` | `candidate` | `/login` | Trần Lan Anh — `open_to_work`, đã ghim bài & có CV v1 |
| `sv3@hustlyspace.local` | `candidate` | `/login` | Lê Quang Huy — `open_to_work`, đã ghim bài & có CV v1 |
| `sv4@hustlyspace.local` | `candidate` | `/login` | Phạm Thảo Vy — `open_to_work`, đã ghim |
| `sv5@hustlyspace.local` | `candidate` | `/login` | Đỗ Đức Anh — `open_to_work`, đã ghim |
| `sv6@hustlyspace.local` | `candidate` | `/login` | Vũ Khánh Linh — `open_to_work = false` |
| `sv7@hustlyspace.local` | `candidate` | `/login` | Bùi Gia Bảo — `open_to_work = false` |
| `sv8@hustlyspace.local` | `candidate` | `/login` | Hoàng Mai Chi — `open_to_work = false` |

### Gợi ý kịch bản trải nghiệm trọn luồng
1. Đăng nhập thành viên Hustlyspace tại **`/admin/login`** (`admin@hustlyspace.local`) → mở `/admin/contests` → tạo/chọn cuộc thi, import CSV và bấm **Xác thực Hustlyspace**; mở `/admin` xem doanh thu theo tháng, gói đang hoạt động, `FinNova Labs` sắp hết hạn trong 7 ngày và cập nhật giá/hạn mức gói.
2. Đăng nhập Sinh viên tại **`/login`** (`sv1@hustlyspace.local`) → mở `/me/vault` để ghim/sắp xếp mục (thử ghim cuộc thi nội bộ để thấy lỗi tiếng Việt rõ ràng) → mở `/u/6` xem hồ sơ công khai → mở `/me/cv` bấm **Tạo lại CV phiên bản mới** → mở `/me/jobs` để xem điểm phù hợp & bấm **Ứng tuyển**.
3. Đăng nhập Doanh nghiệp tại **`/login`** (`talent@nexgen.local`) → vào `/buyer/search` thấy màn hình **Nâng cấp để tìm hồ sơ** (chặn hoàn toàn dữ liệu) → chọn đăng ký gói **Basic** → lọc theo từ khóa/kỹ năng → mở khóa hồ sơ `sv2` → xem liên hệ và CV đầy đủ.
