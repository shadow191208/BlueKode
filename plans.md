# Kế Hoạch Thực Hiện (Plans)

- **Tác vụ:** Cập nhật `.gitignore` theo cấu trúc thư mục mới ở root, kiểm định QA, đồng bộ thay đổi lên GitHub (`https://github.com/shadow191208/BlueKode.git`) và đảm bảo chương trình đang chạy tại `http://127.0.0.1:8000`.
- **Ngày tạo:** 2026-12-19
- **Trạng thái tổng thể:** Đang thực hiện

## Danh Sách Các Bước

### Bước 1: Cập nhật `.gitignore` cho cấu trúc thư mục gốc
- **Trạng thái:** [x]
- **Mục tiêu:** Đảm bảo `.gitignore` chặn chính xác các file SQLite DB và thư mục upload nằm tại `data/` sau khi chuyển mã nguồn từ `contestcv/` ra thư mục gốc.
- **Phạm vi file:** `.gitignore`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] `data/*.db`, `data/*.db-journal`, `data/*.db-wal`, `data/*.db-shm`, `data/uploads/` đều được ignore.
  - [x] `git status` không liệt kê `data/app.db` hoặc file upload/secret/cache nào vào danh sách untracked có thể commit.

### Bước 2: Kiểm định QA trước khi commit & push
- **Trạng thái:** [x]
- **Mục tiêu:** Xác nhận mã nguồn hiện tại an toàn (không có secret/DB/venv/pycache bị stage), `.gitignore` hoạt động đúng, và kết quả kiểm thử `pytest` gần nhất đạt 100%.
- **Phạm vi file:** Toàn bộ working tree (kiểm tra read-only), `plans.md`, `process.md`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [x] Không có `.env`, API key, token, mật khẩu, `data/app.db`, `data/uploads/`, `.venv/`, `__pycache__/` trong danh sách thay đổi sẽ commit.
  - [x] Bộ test `pytest` đạt `36/36 passed`.

### Bước 3: Commit và Push lên GitHub
- **Trạng thái:** [/]
- **Mục tiêu:** Stage toàn bộ thay đổi hợp lệ (kèm `plans.md`, `process.md`), commit theo quy ước và push lên nhánh `main` của `https://github.com/shadow191208/BlueKode.git`.
- **Phạm vi file:** Git index / branch `main`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [ ] Commit chứa đầy đủ thay đổi cấu trúc, `.gitignore`, `plans.md` và `process.md`.
  - [ ] `git push origin main` thành công (mã thoát `0`).
  - [ ] Ghi nhận commit hash vào `process.md` và đồng bộ lên GitHub.

### Bước 4: Xác nhận chương trình đang chạy (QA tổng thể cuối)
- **Trạng thái:** [ ]
- **Mục tiêu:** Xác nhận server FastAPI đang chạy ổn định tại `http://127.0.0.1:8000` và các route chính phản hồi `200 OK`.
- **Phạm vi file:** Runtime server (`uvicorn app.main:app`)
- **Tiêu chí hoàn thành (QA Criteria):**
  - [ ] Server lắng nghe trên `http://127.0.0.1:8000`.
  - [ ] Các endpoint chính (`/`, `/login`, `/register`, `/admin/login`, `/contests`, `/static/style.css`, `/static/app.js`) trả về `HTTP 200`.
