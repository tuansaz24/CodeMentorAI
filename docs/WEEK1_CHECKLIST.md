# Checklist Hoàn tất Tuần 1 (Giai đoạn 1) — Nhánh `dev/tuan`

Phụ trách đầu mối DB & System: **Vũ Xuân Tuấn** (`MSV: 23103100035`)  
GVHD: **ThS. Trần Thị Huệ** | Nhóm: Tuấn (`dev/tuan`) · Long (`dev/long`) · Tâm (`dev/tam`) — UNETI

## Phần việc của Vũ Xuân Tuấn (System, DB & Sandbox)
- [x] Khởi tạo cấu trúc monorepo (`backend/`, `frontend/`, `sandbox/`, `analysis_engine/`, `docs/`).
- [x] Viết `docker-compose.yml` (`postgres:16-alpine`, `redis:7-alpine`, `healthcheck`, volume `pgdata`).
- [x] Tạo `.env.example`, `.gitignore` và cấu hình `.env` cục bộ.
- [x] Chốt ERD 7 bảng (`UUID / ENUM / JSONB`) khớp Báo cáo Chương 2 → [`docs/ERD.md`](ERD.md).
- [x] Chốt API Contract 12 endpoint (`Bảng 2.14`) → [`docs/API_CONTRACT.md`](API_CONTRACT.md) & [`docs/openapi.json`](openapi.json).
- [x] Viết migration Alembic `0001_initial_schema.py` (hỗ trợ cả `upgrade` và `downgrade` dọn sạch PostgreSQL `ENUM`).
- [x] Viết `seed_data.py` idempotent dùng `uuid5` tất định (1 admin, 1 giảng viên, 2 sinh viên, 1 lớp, 3 bài tập × 4 test-case).
- [x] Tích hợp kiểm tra PostgreSQL + Redis trong `GET /health` và viết script kiểm chứng tự động [`backend/scripts/verify_week1.py`](../backend/scripts/verify_week1.py).
- [x] Xác minh toàn bộ bằng `pytest` + kiểm chứng trực tiếp trên Docker PostgreSQL 16 & Redis 7.

## Kiểm chứng đồng bộ trên cả 3 máy (trước khi mở PR / sang Tuần 2)
1. **Cả 3 người** chạy lệnh:
   ```powershell
   cd C:\KLTN\codementor-ai
   docker compose up -d --wait
   cd backend
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe -m app.seed_data
   .\.venv\Scripts\python.exe scripts\verify_week1.py
   ```
2. **DBeaver:** mở kết nối `localhost:5432`, DB `codementor`, user `admin`, pass `password123` → xác nhận đủ **7 bảng**, `id` kiểu `uuid`, 3 kiểu `ENUM`, 2 cột `jsonb`, và đủ `4 users / 1 class / 3 problems / 12 test_cases`.
3. **Long** xác nhận mock JSON (`GET /api/submissions/mock`) đủ trường hiển thị UI; **Tâm** xác nhận `ast_fingerprints` + `ai_feedback.logic_flaws` (`JSONB` array) và điền `GEMINI_API_KEY` trong `.env`.
4. Mỗi người giữ **1 nhánh riêng duy nhất** (`dev/tuan`, `dev/long`, `dev/tam`), làm xong tuần nào commit/push tuần đó lên nhánh riêng của mình (VD: `feat(week1): ...`, `feat(week2): ...`), sau đó mở **Pull Request** vào `main` khi chốt mốc tuần để nhóm đồng bộ.
