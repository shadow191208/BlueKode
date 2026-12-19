# Nhật Ký Tiến Trình (Process Log)

- **Tác vụ:** Cập nhật `.gitignore` theo cấu trúc thư mục gốc mới, kiểm định QA, đồng bộ thay đổi lên GitHub và xác nhận chương trình đang chạy.
- **Repository:** https://github.com/shadow191208/BlueKode.git

---

## [2026-12-19 19:50] Bước 1: Cập nhật `.gitignore` cho cấu trúc thư mục gốc (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất — Chờ QA kiểm tra
- **Những gì đã làm:**
  - Bổ sung các mẫu ignore cho thư mục gốc (`data/*.db`, `data/*.db-journal`, `data/*.db-wal`, `data/*.db-shm`, `data/uploads/`) bên cạnh các mẫu `contestcv/data/...` cũ.
- **File đã tạo/sửa:**
  - `.gitignore` (chỉnh sửa)
  - `plans.md` (tạo mới)
  - `process.md` (tạo mới)
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `git check-ignore -v data/app.db data/uploads/test.pdf .env .venv __pycache__` → Kết quả: `data/app.db`, `data/uploads/test.pdf`, `.env`, `.venv` đều khớp rule ignore.
- **Ghi chú / Phát sinh:** Không có.

### Kết Quả QA — Bước 1 (Lần 1)
- **Trạng thái QA:** `PASS`
- **Chi tiết kiểm tra:**
  - [x] Đúng yêu cầu & tiêu chí trong `plans.md`
  - [x] `data/app.db` và `data/uploads/` đã được ignore chính xác
  - [x] Không làm hỏng các rule ignore hiện có

---

## [2026-12-19 19:51] Bước 2: Kiểm định QA trước khi commit & push (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất — Chờ QA kiểm tra
- **Những gì đã làm:**
  - Kiểm tra toàn bộ danh sách file untracked (`git status -uall --short`) để đảm bảo chỉ có mã nguồn, template, static asset, script, test và tài liệu hợp lệ.
  - Quét các file nhạy cảm (`.env`, `.env.local`, `*.pem`, `*.key`) ngoài `.venv` và `.git` (không phát hiện file nhạy cảm nào).
  - Đối chiếu kết quả chạy bộ kiểm thử `pytest` trước đó trong phiên (`36 passed, 1 warning in 70.53s`).
- **File đã tạo/sửa:**
  - Không sửa mã nguồn (chỉ kiểm tra read-only).
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `.\.venv\Scripts\python.exe -m pytest -v` (với `SQLALCHEMY_DISABLE_CYEXTENSION=1`) → Kết quả: `36 passed, 1 warning in 70.53s`.
  - Quét secret: Không tìm thấy `.env`, `.env.local`, `*.pem`, `*.key` nào.
- **Ghi chú / Phát sinh:** Cảnh báo nhỏ `StarletteDeprecationWarning` về `httpx`/`httpx2` trong `fastapi.testclient`, không ảnh hưởng kết quả test.

### Kết Quả QA — Bước 2 (Lần 1)
- **Trạng thái QA:** `PASS`
- **Chi tiết kiểm tra:**
  - [x] Không có secrets, DB local, uploads, `.venv/` hay `__pycache__/` trong danh sách commit
  - [x] Bộ test `pytest` đạt `36/36 passed`
  - [x] `plans.md` và `process.md` đầy đủ
