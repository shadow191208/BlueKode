# ContestCV — Nền tảng "Cuộc thi → CV → Tuyển dụng" (Local Demo)

Ứng dụng web chạy hoàn toàn trên máy cá nhân (Python 3.11+ + FastAPI + SQLAlchemy 2.x + SQLite + Jinja2), không cần Internet, không cần CDN, không cần Docker và không cần API key để chạy mặc định.

---

## 1. Tính năng chính

- **Sinh viên (`candidate`) — Miễn phí:**
  - Tự động tập hợp toàn bộ kết quả cuộc thi, sản phẩm thi (hỗ trợ bài nhóm qua `submission_members`) và cuộc thi đã tham gia vào **Kho thành tích** (`/me/vault`).
  - Chủ động **ghim / bỏ ghim / đổi thứ tự** các mục muốn hiển thị công khai tại `/u/{id}` (tự động chặn ghim cuộc thi có `allow_public_pin = false`).
  - Bật/tắt `open_to_work` và chế độ công khai/riêng tư (`visibility`).
  - **Tổng hợp CV** (`/me/cv`) từ bio và các mục đã ghim với số liệu tính bằng SQL (`top_percent`, `level = MAX`, `evidence_count`), lưu lịch sử phiên bản và tự đánh dấu `is_stale` khi hồ sơ thay đổi.
  - Xem danh sách tổ chức đã mở khóa hồ sơ của mình (`/me/unlocks`).
  - Xem **Gợi ý việc làm** (`/me/jobs`) xếp theo % phù hợp kỹ năng, xem kỹ năng còn thiếu và ứng tuyển (1 lần/tin).
- **Ban tổ chức (`organizer`):**
  - Tạo, sửa cuộc thi (`/organizer/contests`), nhập kết quả thủ công hoặc **Import CSV** (`candidate_email,score,rank,award,skills` dạng `Python:90;SQL:80`) kèm báo cáo dòng lỗi chi tiết.
  - Thêm sản phẩm thi nhóm, xác thực kết quả bài thi (`Đã xác thực bởi BTC`).
  - Đăng ký gói theo tháng để tìm, lọc, mở khóa hồ sơ thí sinh và đăng tin tuyển dụng.
- **Nhà tuyển dụng (`recruiter`):**
  - Đăng ký gói theo tháng (**Basic** / **Pro**) qua cổng thanh toán giả lập (`FakeProvider`).
  - Tìm kiếm & lọc ứng viên `open_to_work` theo nhiều kỹ năng (AND/OR + mức tối thiểu), lĩnh vực, số cuộc thi, xác thực BTC, giải thưởng, sắp xếp và phân trang (`/buyer/search`).
  - Mở khóa hồ sơ trong hạn mức của kỳ hiện tại (idempotent, 1 transaction), xem thông tin liên hệ và bản CV đầy đủ (`/buyer/unlocked/{id}`), giữ quyền xem hồ sơ đã mở ngay cả khi gói hết hạn.
  - Đăng tin tuyển dụng kèm kỹ năng yêu cầu và quản lý trạng thái ứng viên (`/buyer/jobs`).
- **Quản trị (`admin`):**
  - Xem tổng quan hệ thống, **doanh thu theo tháng** (`SUM(amount_vnd)` của payments `paid`), số đăng ký đang hoạt động theo gói, danh sách đăng ký hết hạn trong 7 ngày tới, và sửa giá/hạn mức gói (`/admin`).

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

### Giao diện Hustlyspace Sáng/Tối (100% Offline)
- Hệ thống màu, `--home-wash`, `--hero-wash`, bo góc, bóng đổ, badge trạng thái và bố cục 3 cột tham khảo từ `hustlyspace-ui/` và `https://www.hustlyspace.com/`.
- Đủ 2 chế độ **Sáng (`:root`)** và **Tối (`html.dark`)** — riêng trang chủ (`/`) dùng thêm `html.dark body.home-surface` cho nền tối sâu giống hustlyspace.com: mặc định theo `prefers-color-scheme` của hệ điều hành, đổi bằng nút mặt trăng/mặt trời trên navbar và lưu vào `localStorage("cv-theme")` (áp dụng trước khi vẽ trang để không nháy nền).
- Font **Be Vietnam Pro** & **Plus Jakarta Sans** (18 file `.woff2`, 288 KB) cùng logo `logo-icon.svg` & `favicon.ico` được đóng gói cục bộ trong `app/static/` — không gọi CDN bên ngoài.
- Hỗ trợ thanh tìm kiếm toàn chiều ngang, bộ lọc số lượng thật, badge đếm ngược hạn chót, ngăn kéo xem nhanh (**Quick-View Drawer**), tab **Bảng kết quả / Sản phẩm Showcase** (kèm đổi chế độ xem Lưới / Chi tiết / Thu gọn), thanh tiến độ kỹ năng / độ khớp việc làm và chip điền nhanh tài khoản demo trên `/login`.

---

## 5. Tài khoản Demo (Mật khẩu chung: `demo1234`)

| Email | Vai trò | Mật khẩu | Ghi chú |
|---|---|---|---|
| `admin@contestcv.local` | `admin` | `demo1234` | Quản trị doanh thu theo tháng, đăng ký sắp hết hạn & sửa gói |
| `recruiter@contestcv.local` | `recruiter` | `demo1234` | TechCorp Vietnam — Gói **Pro** đang hoạt động, đã mở khóa `sv1` |
| `org1@contestcv.local` | `organizer` | `demo1234` | CLB Fintech & AI HUST — Gói **Basic** sắp hết hạn (còn 3 ngày) |
| `org2@contestcv.local` | `organizer` | `demo1234` | Vietnam UX Community — **Chưa đăng ký gói** (dùng để thử Paywall) |
| `sv1@contestcv.local` | `candidate` | `demo1234` | Nguyễn Minh Nhật — `open_to_work`, đã ghim bài & có CV v1 |
| `sv2@contestcv.local` | `candidate` | `demo1234` | Trần Lan Anh — `open_to_work`, đã ghim bài & có CV v1 |
| `sv3@contestcv.local` | `candidate` | `demo1234` | Lê Quang Huy — `open_to_work`, đã ghim bài & có CV v1 |
| `sv4@contestcv.local` | `candidate` | `demo1234` | Phạm Thảo Vy — `open_to_work`, đã ghim |
| `sv5@contestcv.local` | `candidate` | `demo1234` | Đỗ Đức Anh — `open_to_work`, đã ghim |
| `sv6@contestcv.local` | `candidate` | `demo1234` | Vũ Khánh Linh — `open_to_work = false` |
| `sv7@contestcv.local` | `candidate` | `demo1234` | Bùi Gia Bảo — `open_to_work = false` |
| `sv8@contestcv.local` | `candidate` | `demo1234` | Hoàng Mai Chi — `open_to_work = false` |

### Gợi ý kịch bản trải nghiệm trọn luồng
1. Đăng nhập `org1@contestcv.local` → mở `/organizer/contests` → tạo hoặc chọn cuộc thi, import CSV và bấm **Xác thực BTC**.
2. Đăng nhập `sv1@contestcv.local` → mở `/me/vault` để ghim/sắp xếp mục (thử ghim cuộc thi nội bộ để thấy lỗi tiếng Việt rõ ràng) → mở `/me/cv` bấm **Tạo lại CV phiên bản mới** → mở `/me/jobs` để xem điểm phù hợp & bấm **Ứng tuyển**.
3. Đăng nhập `org2@contestcv.local` → vào `/buyer/search` thấy màn hình **Nâng cấp để tìm hồ sơ** (chặn hoàn toàn dữ liệu) → chọn đăng ký gói **Basic** → lọc theo kỹ năng → mở khóa hồ sơ `sv2` → xem liên hệ và CV đầy đủ.
4. Đăng nhập `admin@contestcv.local` → mở `/admin` xem doanh thu theo tháng, gói đang hoạt động, `org1` sắp hết hạn trong 7 ngày và cập nhật giá/hạn mức gói.
