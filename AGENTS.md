---
description: Quy tắc làm việc bắt buộc cho Gemini trong workspace BlueKode (plans.md, process.md, QA Gate, và đồng bộ GitHub).
---

# AGENTS.md — Quy Tắc Làm Việc Bắt Buộc Cho Gemini

Mọi tác vụ lập trình, chỉnh sửa mã nguồn, cấu hình hoặc triển khai tính năng trong workspace **BlueKode** đều **BẮT BUỘC** phải tuân thủ nghiêm ngặt quy trình 4 giai đoạn dưới đây. Không được bỏ bước, làm tắt, tự ý kết luận hoàn thành khi chưa qua QA, hoặc quên đồng bộ cập nhật lên GitHub.

> **Ngoại lệ duy nhất:** Các câu hỏi hỏi-đáp thuần túy, giải thích khái niệm hoặc tra cứu thông tin không làm thay đổi mã nguồn/tệp tin.

---

## Tổng Quan Quy Trình

```text
Nhận tác vụ
   │
   ▼
[1] Lập kế hoạch chi tiết ──► Tạo/cập nhật plans.md
   │
   ▼
[2] Thực hiện từng bước ───► Code theo đúng bước hiện tại
   │                          ──► Cập nhật plans.md & ghi log vào process.md
   ▼
[3] Kiểm định QA (QA Gate) ─► QA kiểm tra code, test, build, đối chiếu plans.md
   │
   ├── FAIL ──► Ghi lỗi vào process.md ──► Quay lại bước [2] sửa lỗi ──► QA kiểm tra lại
   │
   └── PASS ──► Ghi kết quả PASS vào process.md ──► Đánh dấu [x] trong plans.md
                  │
                  ▼
[4] Cập nhật lên GitHub ───► Commit (kèm plans.md & process.md) & Push lên
                  │           https://github.com/shadow191208/BlueKode.git
                  │           ──► Ghi nhận commit hash vào process.md
                  │
                  ├── Còn bước tiếp theo ──► Quay lại [2] cho bước kế tiếp
                  └── Hết tất cả bước ────► QA tổng thể lần cuối ──► Push bản cuối ──► Bàn giao
```

---

## Quy Tắc 1: Luôn Lập Kế Hoạch Trong `plans.md`

Trước khi viết bất kỳ dòng code nào hoặc chỉnh sửa tệp tin:

1. **Tạo hoặc cập nhật file `plans.md`** ở thư mục gốc của tác vụ/dự án.
2. **Phân rã tác vụ thành các bước tuần tự** (`Bước 1`, `Bước 2`, ...) sao cho mỗi bước đủ nhỏ, độc lập tương đối và có thể kiểm chứng được.
3. Mỗi bước trong `plans.md` phải nêu rõ:
   - **Mục tiêu** của bước.
   - **Phạm vi thực hiện** (các file/module dự kiến tạo hoặc sửa).
   - **Tiêu chí hoàn thành (Acceptance Criteria)** để QA dùng làm căn cứ nghiệm thu.
   - **Trạng thái**: `[ ]` Chưa làm · `[/]` Đang làm · `[!]` QA yêu cầu làm lại · `[x]` Đã PASS QA.
4. **Tuân thủ thứ tự**: Thực hiện lần lượt từng bước trong `plans.md`. Nếu phát sinh thay đổi yêu cầu hoặc cần bổ sung bước mới, phải cập nhật `plans.md` trước khi thực hiện.

### Mẫu `plans.md`

```markdown
# Kế Hoạch Thực Hiện (Plans)

- **Tác vụ:** <Tên và mô tả ngắn gọn yêu cầu>
- **Ngày tạo:** YYYY-MM-DD
- **Trạng thái tổng thể:** Đang thực hiện | Chờ QA | Hoàn thành

## Danh Sách Các Bước

### Bước 1: <Tên bước>
- **Trạng thái:** [ ]
- **Mục tiêu:** <Kết quả cần đạt>
- **Phạm vi file:** `path/to/file1`, `path/to/file2`
- **Tiêu chí hoàn thành (QA Criteria):**
  - [ ] <Tiêu chí 1>
  - [ ] <Tiêu chí 2>

### Bước 2: <Tên bước>
- **Trạng thái:** [ ]
- **Mục tiêu:** ...
- **Phạm vi file:** ...
- **Tiêu chí hoàn thành (QA Criteria):**
  - [ ] ...
```

---

## Quy Tắc 2: Luôn Ghi Nhận Tiến Trình Trong `process.md`

1. **Khởi tạo file `process.md`** ngay khi bắt đầu thực hiện bước đầu tiên (hoặc ghi nối tiếp theo thứ tự thời gian nếu file đã tồn tại).
2. **Cập nhật ngay sau mỗi bước** (không chờ làm xong hết mới ghi):
   - Khi bắt đầu một bước, chuyển trạng thái bước đó sang `[/]` trong `plans.md`.
   - Khi thực hiện xong một bước, ghi đầy đủ nhật ký vào `process.md`.
   - Khi QA kiểm tra (dù `PASS` hay `FAIL`), phải ghi kết quả kiểm tra và các chỉnh sửa khắc phục vào `process.md`.
   - Khi đẩy thay đổi lên GitHub, ghi nhận nhánh và commit hash vào `process.md`.
3. **Nội dung bắt buộc cho mỗi mục trong `process.md`**:
   - Bước tương ứng trong `plans.md` và mốc thời gian.
   - **Đã làm gì**: Mô tả cụ thể thay đổi logic/giao diện/cấu hình.
   - **Các file đã tác động**: Liệt kê rõ file tạo mới, chỉnh sửa, hoặc xóa.
   - **Lệnh / Kiểm chứng đã chạy**: Build, lint, test và tóm tắt kết quả thực tế.
   - **Vấn đề gặp phải & cách xử lý** (nếu có).
   - **Kết quả QA**: `PASS` / `FAIL` kèm chi tiết phản hồi từ QA.
   - **Cập nhật GitHub**: Nhánh (`branch`), commit message và commit hash.

### Mẫu `process.md`

```markdown
# Nhật Ký Tiến Trình (Process Log)

- **Tác vụ:** <Tên tác vụ>
- **Repository:** https://github.com/shadow191208/BlueKode.git

---

## [YYYY-MM-DD HH:mm] Bước 1: <Tên bước> (Lần 1)
- **Trạng thái thực hiện:** Đã hoàn tất code — Chờ QA kiểm tra
- **Những gì đã làm:**
  - <Mô tả công việc 1>
  - <Mô tả công việc 2>
- **File đã tạo/sửa:**
  - `path/to/file1` (tạo mới)
  - `path/to/file2` (chỉnh sửa)
- **Kiểm chứng kỹ thuật:**
  - Lệnh: `<command>` → Kết quả: `<pass/fail + tóm tắt>`
- **Ghi chú / Phát sinh:** <Không có hoặc mô tả vấn đề>

### Kết Quả QA — Bước 1 (Lần 1)
- **Trạng thái QA:** `FAIL` | `PASS`
- **Chi tiết kiểm tra:**
  - [x] Đúng yêu cầu & tiêu chí trong `plans.md`
  - [x] Không lỗi cú pháp / build / lint / test
  - [ ] Edge cases & xử lý lỗi
- **Lỗi cần sửa (nếu FAIL):**
  1. `[File:Line]` Mô tả lỗi, hành vi thực tế vs mong đợi, yêu cầu khắc phục.
- **Cập nhật GitHub (khi PASS):**
  - Branch: `<main | feature/...>`
  - Commit: `<short-hash>` — `<commit message>`
  - Trạng thái push: `Thành công` | `Thất bại (<lý do>)`
- **Hành động tiếp theo:** Sửa các lỗi trên và nộp lại QA / Chuyển sang Bước 2.
```

---

## Quy Tắc 3: Kiểm Định QA Bắt Buộc Sau Mỗi Tác Vụ & Vòng Lặp Làm Lại

Mỗi khi code xong một bước hoặc hoàn thành một tác vụ, **tuyệt đối không được tự ý kết luận hoàn thành**. Phải chuyển sang vai trò **QA Reviewer** độc lập (nếu môi trường hỗ trợ subagent, ưu tiên gọi subagent QA riêng biệt; nếu không, thực hiện phiên rà soát QA nghiêm ngặt như một kỹ sư QA độc lập đọc lại toàn bộ diff và chạy kiểm chứng thực tế).

### 1. Checklist Kiểm Tra Của QA

QA bắt buộc phải kiểm tra toàn bộ các hạng mục sau:

1. **Đối chiếu yêu cầu & `plans.md`**:
   - Code đã đáp ứng đầy đủ 100% yêu cầu của người dùng và mọi tiêu chí hoàn thành (Acceptance Criteria) của bước trong `plans.md` chưa?
   - Có bỏ sót trường hợp nào hoặc làm dư/phá vỡ phạm vi không?
2. **Chất lượng & tính đúng đắn của code**:
   - Logic có chính xác không? Các trường hợp biên (null/undefined, mảng rỗng, lỗi mạng, dữ liệu không hợp lệ...) đã được xử lý chưa?
   - Có bug tiềm ẩn, memory leak, lỗi bảo mật cơ bản hoặc làm hỏng tính năng hiện có (regression) không?
   - Code có sạch, dễ đọc, tuân thủ convention của dự án không?
3. **Kiểm chứng thực tế (Không đoán mò)**:
   - Chạy thực tế các công cụ kiểm tra sẵn có của dự án: `lint`, `typecheck`, `test`, `build`, hoặc chạy thử ứng dụng/script.
   - Mọi kết luận `PASS` phải dựa trên kết quả chạy thực tế.
4. **Kiểm tra hồ sơ quy trình**:
   - `plans.md` đã được cập nhật đúng trạng thái chưa?
   - `process.md` đã ghi đầy đủ những gì đã làm và các file bị thay đổi chưa?

### 2. Quy Tắc Đánh Giá & Yêu Cầu Làm Lại

- **Nếu phát hiện BẤT KỲ lỗi sai, thiếu sót hoặc kiểm thử thất bại nào → Kết luận `FAIL`**:
  1. Đánh dấu bước đó là `[!]` trong `plans.md`.
  2. Ghi rõ kết luận `FAIL` và danh sách từng lỗi (vị trí file/dòng, nguyên nhân, yêu cầu sửa cụ thể) vào `process.md`.
  3. **Yêu cầu làm lại**: Quay lại chỉnh sửa code để khắc phục triệt để tất cả các lỗi QA nêu ra.
  4. Ghi nhận bản sửa (ví dụ: `Lần 2`) vào `process.md`.
  5. **Nộp lại cho QA kiểm tra lại từ đầu** (bao gồm cả kiểm tra xem bản sửa có gây lỗi mới không).
- **Chỉ khi đạt 100% tiêu chí → Kết luận `PASS`**:
  1. Ghi kết luận `PASS` vào `process.md`.
  2. Đánh dấu `[x]` cho bước tương ứng trong `plans.md`.
  3. Thực hiện **Quy Tắc 4** (commit & push lên GitHub) rồi chuyển sang bước kế tiếp.
- **QA Tổng Thể Cuối Tác Vụ**:
  - Sau khi bước cuối cùng đạt `PASS`, QA phải chạy thêm một lượt kiểm tra tổng thể toàn bộ tác vụ (integration/build/test toàn dự án và đối chiếu lại yêu cầu ban đầu của người dùng).
  - Chỉ bàn giao kết quả cuối cùng cho người dùng sau khi **QA tổng thể đạt `PASS`** và bản cập nhật cuối đã được đẩy lên GitHub.
- **Ngưỡng dừng an toàn**:
  - Nếu cùng một lỗi bị `FAIL` liên tiếp quá **3 lần** do thiếu thông tin, mâu thuẫn yêu cầu hoặc phụ thuộc ngoài tầm kiểm soát, dừng vòng lặp, ghi rõ hiện trạng vào `process.md` và báo cáo trực tiếp cho người dùng để xin quyết định.

---

## Quy Tắc 4: Luôn Cập Nhật Các Lần Thay Đổi Lên GitHub

Mọi lần cập nhật đã được kiểm chứng trong workspace này đều **BẮT BUỘC** phải được đồng bộ lên GitHub repository chính thức:

- **Remote Repository:** `https://github.com/shadow191208/BlueKode.git`

### 1. Thời Điểm Phải Commit & Push

1. **Sau mỗi bước đạt `QA PASS`** trong `plans.md`.
2. **Sau mỗi đợt cập nhật tài liệu, quy tắc hoặc cấu hình dự án** đã hoàn tất.
3. **Sau khi hoàn thành QA tổng thể cuối tác vụ** (đảm bảo phiên bản mới nhất của mã nguồn, `plans.md` và `process.md` đều đã nằm trên GitHub trước khi bàn giao).

### 2. Quy Trình Đồng Bộ GitHub Bắt Buộc

1. **Kiểm tra Git & Remote**:
   - Chạy `git status` và `git remote -v`.
   - Xác minh `origin` trỏ đúng tới `https://github.com/shadow191208/BlueKode.git`. Nếu thư mục chưa có `.git` hoặc sai remote, báo rõ cho người dùng hoặc khởi tạo/cấu hình đúng `origin` trước khi push.
2. **An toàn tệp tin & `.gitignore` (Bắt buộc)**:
   - Kiểm tra kỹ danh sách file trước khi `git add`.
   - **TUYỆT ĐỐI KHÔNG** commit hoặc push file chứa thông tin nhạy cảm (`.env`, `.env.local`, API keys, tokens, mật khẩu, chứng chỉ) hay thư mục phụ thuộc/build nặng (`node_modules/`, `dist/`, `.next/`, `build/`, `__pycache__/`, file log tạm). Đảm bảo các mẫu này đã có trong `.gitignore`.
3. **Đồng bộ trước khi Push**:
   - Kiểm tra nhánh hiện tại và đồng bộ với remote (`git fetch origin` / `git pull --rebase origin <branch>`) nếu remote có commit mới để tránh xung đột hoặc mất dữ liệu.
   - **Không bao giờ dùng `git push --force`** lên nhánh chính (`main`/`master`) trừ khi người dùng yêu cầu trực tiếp.
4. **Commit rõ ràng theo quy ước**:
   - Luôn đưa cả thay đổi mã nguồn, `plans.md` và `process.md` vào đợt cập nhật.
   - Viết commit message rõ ràng, ngắn gọn, thể hiện đúng bước hoặc nội dung thay đổi:
     - `feat(step-N): <mô tả tính năng/bước hoàn thành>`
     - `fix(qa): <mô tả lỗi được QA phát hiện và đã khắc phục>`
     - `docs: <cập nhật plans.md, process.md, AGENTS.md, tài liệu>`
     - `chore: <cập nhật cấu hình, dọn dẹp>`
5. **Push & Ghi nhận bằng chứng**:
   - Chạy `git push origin <branch>` (hoặc `git push -u origin <branch>` nếu là lần đầu đẩy nhánh).
   - Xác nhận lệnh push trả về mã thành công.
   - Ghi lại **nhánh** và **commit hash** (hoặc báo rõ nguyên nhân nếu gặp lỗi xác thực GitHub / lỗi mạng / xung đột merge) vào `process.md` và thông báo trong phản hồi cho người dùng.

---

## Nguyên Tắc Không ĐƯỢC Vi Phạm

1. **Không code trước khi có `plans.md`.**
2. **Không thực hiện xong bước mà quên cập nhật `process.md`.**
3. **Không tự cho `PASS` khi chưa chạy kiểm chứng thực tế hoặc bỏ qua lỗi nhỏ.**
4. **Không ẩn lỗi hay xóa lịch sử thất bại trong `process.md`** — luôn giữ nguyên lịch sử các lần làm lại để tiện truy vết.
5. **Không commit/push secrets, `.env` hoặc thư mục build/phụ thuộc (`node_modules/`, ...) lên GitHub.**
6. **Không bàn giao cho người dùng khi `plans.md` còn bước chưa `[x]`, chưa có xác nhận `QA PASS` cuối cùng, hoặc chưa cập nhật thay đổi lên `https://github.com/shadow191208/BlueKode.git`.**
