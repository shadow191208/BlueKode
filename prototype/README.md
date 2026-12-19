# Hustlyspace (ContestCV) — Static HTML/CSS/JS Prototype

Bản xuất tĩnh toàn bộ giao diện web (HTML, CSS, JS, fonts, images) để deploy lên **Vercel**.
Không chỉnh sửa hay xóa bất kỳ file nào trong dự án FastAPI gốc.

## Deploy lên Vercel

```bash
cd prototype
npx vercel --prod
```

Hoặc tạo project mới trên Vercel từ repo GitHub `shadow191208/BlueKode` với **Root Directory** = `prototype` (Framework Preset: `Other`).

## Chuyển nhanh các màn hình
Dùng nút **Prototype ▾** ở góc dưới bên phải để chuyển nhanh giữa 4 nhóm màn hình:
- Khách / Công khai (`/`, `/contests`, `/contests/1..4`, `/u/6..13`, `/login`, `/register`, `/admin/login`)
- Sinh viên (`/me/vault`, `/me/cv`, `/me/jobs`, `/me/unlocks`, `/dashboard`)
- Doanh nghiệp B2B (`/buyer/overview`, `/buyer/search`, `/buyer/unlocked`, `/buyer/shortlist`, `/buyer/compare`, `/buyer/interviews`, `/buyer/jobs`, `/billing`, `/buyer/upgrade-required`)
- Admin Hustlyspace (`/admin`, `/admin/contests`, `/admin/contests/1..4`)
