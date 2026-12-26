# CodeMentor AI — Nền tảng Chấm điểm Tự động & Đánh giá Chất lượng Mã nguồn (AST + LLM)

Đề tài Khóa luận / Đồ án — **Trường Đại học Kinh tế - Kỹ thuật Công nghiệp (UNETI)**, Ngành **Trí tuệ nhân tạo**.

**Nhóm thực hiện (Giai đoạn 1 — nhánh `main`):**
- **Vũ Xuân Tuấn** (`MSV: 23103100035`) — System, Sandbox & Core DB Owner
- **Trần Đức Long** — Web Full-stack & UI/UX
- **Nguyễn Văn Tâm** — AI, AST & Kiểm thử (QA)

---

## Cấu trúc thư mục Monorepo

```text
codementor-ai/
├── docker-compose.yml       # Chạy chung PostgreSQL 16 + Redis 7
├── .env.example             # Mẫu biến môi trường (DB_URL, REDIS_URL, GEMINI_API_KEY)
├── .gitignore               # Bỏ qua venv, node_modules, .env, *.db
├── backend/                 # API chính (FastAPI, SQLAlchemy, Alembic migration, seed_data)
├── frontend/                # Khung giao diện (React/Next.js + Monaco Editor — Giai đoạn 2)
├── sandbox/                 # Khung Docker Sandbox cô lập C/C++, Java, Python (Giai đoạn 2)
└── analysis_engine/         # Khung AST (Tree-sitter + Winnowing) & LLM Service (Giai đoạn 2)
```

---

## Hướng dẫn đồng bộ Giai đoạn 1 trên cả 3 máy

### 1. Phần mềm cần cài
- **VS Code** (extension: Python, Docker, Prettier, Thunder Client)
- **Docker Desktop** (Windows: bật WSL 2 backend trong Settings)
- **Python 3.11+** & **Node.js LTS**
- **Git** & **DBeaver** (hoặc pgAdmin)

Kiểm tra phiên bản:
```bash
python --version
node -v
git --version
docker --version
```

### 2. Khởi tạo môi trường từ `.env.example`
```powershell
Copy-Item .env.example .env
# (Nguyễn Văn Tâm điền GEMINI_API_KEY cá nhân vào .env)
```

### 3. Khởi động hạ tầng PostgreSQL 16 + Redis 7
```bash
docker compose up -d
docker compose ps
```

### 4. Cài thư viện Backend, chạy Migration (7 bảng) & Seed Data
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Tạo đủ 7 bảng cốt lõi trong PostgreSQL
alembic upgrade head

# Nạp dữ liệu mẫu (idempotent: chạy lại nhiều lần không bị trùng)
python -m app.seed_data

# Chạy server FastAPI kiểm thử API Contract
uvicorn app.main:app --reload --port 8000
```
Mở tài liệu Swagger UI tại `http://localhost:8000/docs`.

### 5. Kiểm chứng chung bằng DBeaver (kết thúc Giai đoạn 1)
Kết nối PostgreSQL:
- **Host:** `localhost`
- **Port:** `5432`
- **Database:** `codementor`
- **User:** `admin`
- **Password:** `password123`

Xác nhận đủ **7 bảng cốt lõi**:
1. `users` (`id, full_name, email, password_hash, role`)
2. `classes` (`id, name, lecturer_id, semester`)
3. `problems` (`id, class_id, title, description, time_limit_ms, memory_limit_kb, plagiarism_threshold`)
4. `test_cases` (`id, problem_id, input_data, expected_output, is_hidden`)
5. `submissions` (`id, problem_id, user_id, language, source_code, status, runtime_ms, memory_kb, created_at`)
6. `ast_fingerprints` (`id, submission_id, problem_id, tier, hash_values_json`)
7. `ai_feedback` (`id, submission_id, time_complexity, space_complexity, logic_flaws, optimization_hint`)

Và dữ liệu mẫu từ `seed_data.py`:
- **1 admin:** `admin@codementor.local` / `Admin@123`
- **1 giảng viên:** `lecturer@codementor.local` / `Lecturer@123`
- **2 sinh viên:** `sv1@codementor.local` / `Student@123`, `sv2@codementor.local` / `Student@123`
- **1 lớp học mẫu** (`Lập trình C++/Python nâng cao - K19`, học kỳ `HK1_2026_2027`)
- **3 bài tập mẫu** kèm bộ test-case công khai (`is_hidden=false`) và ẩn (`is_hidden=true`)

---

## Kiểm thử nhanh (không bắt buộc có Docker)
Trong thư mục `backend/` (sau khi cài `requirements.txt`):
```bash
pytest -v
```
Bộ test sử dụng SQLite tạm để xác minh migration 7 bảng, `seed_data` idempotent và các endpoint khung FastAPI.

---

## Quy tắc chuyển sang Giai đoạn 2 (chia 3 nhánh)
Chỉ tách nhánh sau khi cả 3 máy đã kiểm chứng xong 7 bảng & seed data trên `main`:
- **Vũ Xuân Tuấn:** `feat/docker-sandbox`, `feat/redis-queue`, `chore/db-update-*` (chỉ Tuấn tạo migration DB)
- **Trần Đức Long:** `feat/auth-crud`, `feat/monaco-editor`, `feat/plagiarism-ui`
- **Nguyễn Văn Tâm:** `feat/ast-engine`, `feat/llm-feedback`, `feat/eval-testing`
