---
description: Điểm vào cấu hình rules cho Gemini tại workspace BlueKode — tham chiếu chi tiết và bắt buộc tuân thủ AGENTS.md.
---

# GEMINI.md — Hướng Dẫn Thực Thi & Tham Chiếu Rules Cho Gemini

File này là điểm nạp quy tắc mặc định cho **Gemini** trong toàn bộ workspace `BlueKode`. Khi tiếp nhận bất kỳ tác vụ lập trình, chỉnh sửa tệp tin, cấu hình hay cập nhật dự án nào, Gemini **BẮT BUỘC** đọc và tuân thủ đầy đủ toàn bộ nội dung tại [AGENTS.md](./AGENTS.md).

> **Nguồn quy tắc chính (Single Source of Truth):** [AGENTS.md](./AGENTS.md)
> Nếu có bất kỳ chi tiết mở rộng hoặc mẫu chuẩn nào, luôn đối chiếu và ưu tiên thực thi theo [AGENTS.md](./AGENTS.md).

---

## Bản Đồ Tham Chiếu Chi Tiết Sang `AGENTS.md`

| Giai đoạn | Mục trong `AGENTS.md` | Yêu cầu bắt buộc phải thực thi | Sản phẩm / Bằng chứng đầu ra |
| :--- | :--- | :--- | :--- |
| **1. Lập kế hoạch** | [Quy Tắc 1: Luôn Lập Kế Hoạch Trong `plans.md`](./AGENTS.md#quy-tắc-1-luôn-lập-kế-hoạch-trong-plansmd) | Tạo/cập nhật `plans.md` trước khi code; chia tác vụ thành các bước tuần tự kèm mục tiêu, phạm vi file, tiêu chí nghiệm thu (QA Criteria) và trạng thái (`[ ]`, `[/]`, `[!]`, `[x]`). | File `plans.md` đúng mẫu trong `AGENTS.md` |
| **2. Ghi tiến trình** | [Quy Tắc 2: Luôn Ghi Nhận Tiến Trình Trong `process.md`](./AGENTS.md#quy-tắc-2-luôn-ghi-nhận-tiến-trình-trong-processmd) | Khởi tạo và ghi nhật ký vào `process.md` ngay sau **mỗi bước** thực hiện: việc đã làm, file tác động, lệnh kiểm chứng thực tế, vấn đề phát sinh, kết quả QA và thông tin commit GitHub. | File `process.md` cập nhật liên tục theo mốc thời gian |
| **3. Kiểm định QA** | [Quy Tắc 3: Kiểm Định QA Bắt Buộc Sau Mỗi Tác Vụ & Vòng Lặp Làm Lại](./AGENTS.md#quy-tắc-3-kiểm-định-qa-bắt-buộc-sau-mỗi-tác-vụ--vòng-lặp-làm-lại) | Sau mỗi bước code và sau khi hoàn tất toàn bộ tác vụ, chuyển sang kiểm tra QA độc lập (ưu tiên subagent QA nếu có). Đối chiếu `plans.md`, review logic/edge cases, chạy lint/test/build thực tế. Nếu **`FAIL`** → đánh dấu `[!]`, ghi lỗi vào `process.md`, **sửa lại code và nộp QA kiểm tra lại** cho đến khi **`PASS`** (dừng báo người dùng nếu lỗi lặp lại > 3 lần). | Biên bản QA `PASS`/`FAIL` trong `process.md` + bước đạt `[x]` trong `plans.md` |
| **4. Đồng bộ GitHub** | [Quy Tắc 4: Luôn Cập Nhật Các Lần Thay Đổi Lên GitHub](./AGENTS.md#quy-tắc-4-luôn-cập-nhật-các-lần-thay-đổi-lên-github) | Sau mỗi bước đạt `QA PASS`, sau cập nhật cấu hình/tài liệu quan trọng, và sau QA tổng thể cuối tác vụ: kiểm tra `.gitignore` (không push `.env`/secrets/`node_modules`), commit rõ ràng kèm `plans.md` & `process.md`, push lên `https://github.com/shadow191208/BlueKode.git`, và lưu lại commit hash vào `process.md`. | Commit & Push thành công lên `origin` (`BlueKode.git`) + ghi hash vào `process.md` |

---

## Tóm Tắt Nhanh Thứ Tự Thực Thi Bắt Buộc

1. **Đọc kỹ [AGENTS.md](./AGENTS.md)** trước khi bắt đầu nếu chưa nắm đầy đủ mẫu `plans.md`, mẫu `process.md` hoặc checklist QA.
2. **Không bao giờ viết code trước khi tạo/cập nhật `plans.md`.**
3. **Luôn cập nhật `process.md` ngay sau mỗi bước** — tuyệt đối không xóa lịch sử lỗi hay các lần QA `FAIL`.
4. **Mỗi bước code xong bắt buộc qua QA Gate**: `FAIL` thì làm lại và kiểm tra lại từ đầu; chỉ `PASS` mới được đánh dấu `[x]` và đi tiếp.
5. **Luôn đồng bộ các lần cập nhật lên GitHub** tại `https://github.com/shadow191208/BlueKode.git` (đảm bảo không lọt file nhạy cảm và không force-push lên nhánh chính).
6. **Chốt tác vụ**: Chỉ báo cáo hoàn thành cho người dùng khi toàn bộ bước trong `plans.md` là `[x]`, QA tổng thể đạt `PASS`, `process.md` đã ghi đầy đủ và bản cập nhật cuối đã được push lên GitHub.

---

## Tham Chiếu Các Mục Bổ Sung Trong `AGENTS.md`

- **Sơ đồ luồng tổng thể:** [Tổng Quan Quy Trình](./AGENTS.md#tổng-quan-quy-trình)
- **Mẫu chuẩn `plans.md`:** [Mẫu `plans.md`](./AGENTS.md#mẫu-plansmd)
- **Mẫu chuẩn `process.md`:** [Mẫu `process.md`](./AGENTS.md#mẫu-processmd)
- **Checklist kiểm tra QA chi tiết:** [Checklist Kiểm Tra Của QA](./AGENTS.md#1-checklist-kiểm-tra-của-qa)
- **Quy trình Git & quy ước commit message:** [Quy Trình Đồng Bộ GitHub Bắt Buộc](./AGENTS.md#2-quy-trình-đồng-bộ-github-bắt-buộc)
- **Các điều cấm tuyệt đối:** [Nguyên Tắc Không ĐƯỢC Vi Phạm](./AGENTS.md#nguyên-tắc-không-được-vi-phạm)
