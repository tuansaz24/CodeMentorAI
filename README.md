# CodeMentor AI — Nền tảng Chấm điểm Tự động & Đánh giá Chất lượng Mã nguồn (AST + LLM)

Đề tài Khóa luận Tốt nghiệp — **Trường Đại học Kinh tế - Kỹ thuật Công nghiệp (UNETI)**, Ngành **Trí tuệ nhân tạo**.
Mã nguồn và tài liệu hướng dẫn đã **đồng bộ hoàn toàn** với báo cáo `Bao_cao_KLTN_CodeMentor_AI_Phan_1_va_2.docx` và `Huong_dan_2_Sau_khi_chia_nhanh_va_Phoi_hop_nhom-v3.docx`.

- **Giảng viên hướng dẫn:** ThS. Trần Thị Huệ
- **Lộ trình triển khai:** **4 tuần** (`Tuần 1` chốt nền tảng trên `main`, `Tuần 2–4` phát triển song song 3 nhánh & hoàn thiện)
- **Nhóm thực hiện (3 thành viên):**
  - **Vũ Xuân Tuấn** (`MSV: 23103100035`) — System, DB & Sandbox (Core DB Owner)
  - **Trần Đức Long** — Web Full-stack & UI/UX
  - **Nguyễn Văn Tâm** — AI, AST & Kiểm thử (QA)

---

## Tải về và chạy thử

Cần cài sẵn [Git](https://git-scm.com/downloads), [Docker Desktop](https://www.docker.com/products/docker-desktop/) (phải đang mở), [Python](https://www.python.org/downloads/) 3.10 trở lên và [Node.js](https://nodejs.org/en/download) 22.12 trở lên. Ổ đĩa cần trống khoảng 4 GB, và chưa có chương trình nào dùng các cổng 3000, 5432, 6379, 8000.

**Bước 1. Tải mã, bật cơ sở dữ liệu, dựng image chấm bài.** Nhánh `main` mới chỉ có tuần 1 nên phải lấy `test/gop-tat-ca`. Khi ba nhánh đã gộp vào `main` thì bỏ `-b test/gop-tat-ca` đi.
```powershell
git clone -b test/gop-tat-ca https://github.com/tuansaz24/CodeMentorAI.git
cd CodeMentorAI
Copy-Item .env.example .env
docker compose up -d --wait
docker compose --profile sandbox build
```
Dựng image lần đầu mất vài phút. Gặp `parent snapshot … does not exist` thì chạy lại lệnh cuối.

Ba bước sau, mỗi bước một cửa sổ PowerShell riêng, mở ở thư mục `CodeMentorAI` và cứ để chạy.

**Bước 2. Máy chủ API**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.seed_data
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

**Bước 3. Worker chấm bài.** Chưa bật thì bài nộp nằm chờ mãi.
```powershell
cd backend
.\.venv\Scripts\python.exe -m app.worker
```

**Bước 4. Giao diện**
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Mở <http://localhost:3000> rồi đăng nhập bằng một tài khoản ở đoạn "Dữ liệu mẫu" bên dưới.

- **Nhận xét AI** cần khóa Gemini, mỗi người tự lấy miễn phí ở [Google AI Studio](https://aistudio.google.com/api-keys). Đăng nhập bằng tài khoản quản trị, dán khóa vào trang Cấu hình hệ thống rồi bấm Lưu: trang gọi thử AI và báo lý do nếu khóa chưa dùng được, cách xử lý ở [docs/ANALYSIS_ENGINE.md](docs/ANALYSIS_ENGINE.md) mục 2.8. Nếu điền `GEMINI_API_KEY` vào `.env` thì phải chạy lại dòng cuối của Bước 2. Chưa có khóa thì chỉ phần nhận xét AI không chạy.
- **Tắt:** bấm Ctrl+C ở ba cửa sổ rồi chạy `docker compose down`, dữ liệu vẫn còn. **Lần sau bật lại:** `docker compose up -d --wait`, rồi chạy dòng `cd` và dòng cuối của Bước 2, 3, 4.
- Các lệnh trên gọi thẳng `python.exe` trong `.venv` và `npm.cmd`, vì Windows mặc định chặn script PowerShell nên `Activate.ps1` và `npm` có thể báo "running scripts is disabled on this system".

---

## Cấu trúc thư mục Monorepo

```text
codementor-ai/
├── docker-compose.yml       # PostgreSQL 16 + Redis 7 (healthcheck, dữ liệu lưu trong volume), 3 image chấm bài
├── .env.example             # Mẫu biến môi trường (DB_URL, REDIS_URL, GEMINI_API_KEY, OLLAMA_*)
├── .gitignore               # Bỏ qua .venv, node_modules, .env, *.db
├── docs/                    # ERD.md, API_CONTRACT.md, openapi.json, WEEK1_CHECKLIST.md
├── backend/                 # FastAPI, SQLAlchemy (UUID/ENUM/JSONB), Alembic, seed_data, worker chấm bài (app/worker.py)
├── frontend/                # Khung giao diện (React/Next.js + Tailwind CSS + Monaco Editor — Tuần 2–4)
├── sandbox/                 # Docker Sandbox chấm bài C/C++, Java, Python trong container cô lập
└── analysis_engine/         # Khung AST (Tree-sitter + Winnowing 3 tầng) & LLM Service (Tuần 2–4)
```

**Tài liệu chốt Tuần 1:**
- [`docs/ERD.md`](docs/ERD.md) — Sơ đồ ERD (Mermaid) & ràng buộc 7 bảng `UUID / ENUM / JSONB`.
- [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) — Đặc tả 12 RESTful API (`Bảng 2.14`) & JSON mẫu.
- [`docs/openapi.json`](docs/openapi.json) — Schema OpenAPI import thẳng vào Postman / Thunder Client.
- [`docs/WEEK1_CHECKLIST.md`](docs/WEEK1_CHECKLIST.md) — Checklist kiểm chứng đồng bộ cho cả 3 máy trước khi sang Tuần 2.

---

## Quy trình đồng bộ Giai đoạn 1 trên cả 3 máy

### 1. Khởi tạo `.env` và chạy hạ tầng Docker Compose
```powershell
Copy-Item .env.example .env
# (Nguyễn Văn Tâm điền GEMINI_API_KEY cá nhân vào .env nếu dùng Gemini API)
docker compose up -d --wait
```

### 2. Chạy Migration (7 bảng `UUID / ENUM / JSONB`) & Seed Data
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

alembic upgrade head
python -m app.seed_data
uvicorn app.main:app --reload --port 8000
```
Mở Swagger UI tại `http://localhost:8000/docs` để xem đầy đủ **12 endpoint API Contract** (Bảng 2.14 trong báo cáo) và endpoint mẫu `GET /api/submissions/mock`.

**Mỗi lần kéo mã mới về, chạy lại các lệnh sau.** Dữ liệu đang có được giữ nguyên. Quên chạy migration thì nộp bài báo lỗi 500, quên dựng lại image thì worker báo "không khớp phiên bản, cần dựng lại" và bài nằm chờ.
```powershell
docker compose up -d --wait
docker compose --profile sandbox build
cd backend
pip install -r requirements.txt
alembic upgrade head
```

*(Lưu ý: Nếu máy đã từng chạy migration cũ dùng khóa chính `INTEGER`, hãy reset volume trước khi chạy lại: `docker compose down -v && docker compose up -d --wait && alembic upgrade head && python -m app.seed_data`.)*

### 3. Kiểm chứng 7 bảng cốt lõi trên DBeaver (`localhost:5432` | `codementor` | `admin` / `password123`)
Đồng bộ theo **Bảng 2.7 – 2.13** và **Hình 2.14** của báo cáo Word (PK/FK kiểu `UUID`, `role`/`status`/`tier` kiểu `ENUM`, `hash_values_json`/`logic_flaws` kiểu `JSONB`):
1. `users` (`id UUID, full_name, email UQ, password_hash, role ENUM`)
2. `classes` (`id UUID, name, lecturer_id FK, semester`)
3. `problems` (`id UUID, class_id FK, title, description, time_limit_ms, memory_limit_kb, plagiarism_threshold`)
4. `test_cases` (`id UUID, problem_id FK, input_data, expected_output, is_hidden`)
5. `submissions` (`id UUID, problem_id FK, user_id FK, language, source_code, status ENUM, runtime_ms, memory_kb, created_at, test_results JSONB, compile_output`)
6. `ast_fingerprints` (`id UUID, submission_id FK, problem_id FK, tier ENUM, hash_values_json JSONB`)
7. `ai_feedback` (`id UUID, submission_id FK/UQ, time_complexity, space_complexity, logic_flaws JSONB, optimization_hint`)

Dữ liệu mẫu tất định (`uuid5` giống hệt nhau trên cả 3 máy):
- **1 admin:** `admin@codementor.local` / `Admin@123`
- **1 giảng viên:** `lecturer@codementor.local` / `Lecturer@123` (`ThS. Trần Thị Huệ`)
- **2 sinh viên:** `sv1@codementor.local`, `sv2@codementor.local` / `Student@123`
- **1 lớp học:** `Lập trình C++/Python nâng cao - K19` (`HK1_2026_2027`)
- **3 bài tập mẫu**, mỗi bài 2 test công khai + 2 test ẩn (`12` test-case)

---

## Kiểm thử nhanh
```powershell
cd backend
# Unit test (SQLite tạm, không cần bật Docker)
.\.venv\Scripts\pytest.exe -v
# Kiểm chứng toàn diện trên Docker PostgreSQL 16 + Redis 7 thật
.\.venv\Scripts\python.exe scripts\verify_week1.py
```
Kiểm tra: đủ 7 bảng & cột, `downgrade` → `upgrade` roundtrip, `seed_data` `UUID` idempotent, `ai_feedback.logic_flaws` kiểu mảng JSON, `GET /health`, `GET /api/problems`, `GET /api/submissions/mock`, và đủ 12 API Contract (`Bảng 2.14`) trong OpenAPI.

---

## Docker Sandbox (chấm bài C/C++, Java, Python)
Đứng ở thư mục gốc của kho, với môi trường Python của `backend/` đã bật:
```powershell
# Dựng 3 image chấm bài, làm lại mỗi khi thư mục sandbox/ có thay đổi
docker compose --profile sandbox build
# Chấm 24 bài mẫu: 4 ngôn ngữ, mỗi ngôn ngữ đủ AC, WA, TLE, MLE, CE, RE
python -m sandbox --demo
# Chấm thử một bài của mình
python -m sandbox bai.cpp --input "3 5" --expect "8"
```
Dựng cả ba image cùng lúc, Docker đôi khi báo `parent snapshot … does not exist`. Đó là lỗi của Docker chứ không phải của Dockerfile, chạy lại lệnh là được.

Cách dùng: [`sandbox/README.md`](sandbox/README.md). Thiết kế, lý do chọn, kết quả thử tấn công và số đo p50/p95: [`docs/SANDBOX.md`](docs/SANDBOX.md).

### Judge Worker
Máy chủ API chỉ nhận bài rồi đẩy vào hàng đợi Redis, còn chấm là việc của worker. Mở thêm một cửa sổ PowerShell:
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m app.worker
```
Chưa mở worker thì bài nộp cứ nằm ở trạng thái `PENDING`, mở lên là được chấm. Số bài chấm cùng lúc đặt ở `JUDGE_CONCURRENCY` trong `.env`, mỗi bài dùng tối đa 1 CPU và 512 MB RAM; quản trị viên đổi hai con số này trên trang Cấu hình hệ thống. Tắt Redis, Docker hay worker giữa chừng thì chuyện gì xảy ra: xem mục 5 của [`docs/SANDBOX.md`](docs/SANDBOX.md).

---

## Quy ước nhánh Git (1 người = 1 nhánh riêng, commit theo tuần)
Mỗi thành viên chỉ làm việc trên **1 nhánh duy nhất** và commit theo từng tuần (`feat(week1): ...`, `feat(week2): ...`, `feat(week3): ...`, `feat(week4): ...`), cuối mỗi tuần mở Pull Request gộp vào `main`:
- **Vũ Xuân Tuấn:** `dev/tuan` *(System, DB & Sandbox — duy nhất Tuấn tạo migration DB)*
- **Trần Đức Long:** `dev/long` *(Web Full-stack & UI/UX)*
- **Nguyễn Văn Tâm:** `dev/tam` *(AI, AST & Kiểm thử)*
