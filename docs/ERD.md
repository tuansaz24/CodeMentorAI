# Thiết kế Cơ sở dữ liệu (ERD) — CodeMentor AI

Đồng bộ 100% với **Báo cáo KLTN Chương 2 (`Hình 2.14`, `Bảng 2.7 – 2.13`)**, migration [`0001_initial_schema.py`](../backend/alembic/versions/0001_initial_schema.py) và [`models.py`](../backend/app/models.py).

- **Hệ quản trị CSDL:** PostgreSQL 16 (`postgres:16-alpine`, cổng `5432`, database `codementor`, volume `pgdata`)
- **Kiểu khóa chính / khóa ngoại:** `UUID` trên cả 7 bảng
- **Kiểu ENUM gốc trên PostgreSQL:**
  - `user_role`: `'admin' | 'lecturer' | 'student'`
  - `submission_status`: `'PENDING' | 'AC' | 'WA' | 'TLE' | 'MLE' | 'CE' | 'RE'`
  - `ast_tier`: `'same_class' | 'historical' | 'seed'`
- **Kiểu JSONB:** `ast_fingerprints.hash_values_json`, `ai_feedback.logic_flaws`

## Sơ đồ thực thể – liên kết (ERD)

```mermaid
erDiagram
    users ||--o{ classes : "giang day (lecturer_id)"
    classes ||--o{ problems : "chua (class_id)"
    problems ||--o{ test_cases : "co (problem_id)"
    users ||--o{ submissions : "nop bai (user_id)"
    problems ||--o{ submissions : "thuoc (problem_id)"
    submissions ||--o{ ast_fingerprints : "sinh dau van tay"
    problems ||--o{ ast_fingerprints : "doi chieu theo bai"
    submissions ||--o| ai_feedback : "nhan xet AI (1 - 0..1)"

    users {
        UUID id PK
        VARCHAR_120 full_name
        VARCHAR_150 email UK
        VARCHAR_255 password_hash
        user_role role
    }
    classes {
        UUID id PK
        VARCHAR_150 name
        UUID lecturer_id FK
        VARCHAR_50 semester
    }
    problems {
        UUID id PK
        UUID class_id FK
        VARCHAR_200 title
        TEXT description
        INT time_limit_ms
        INT memory_limit_kb
        FLOAT plagiarism_threshold
    }
    test_cases {
        UUID id PK
        UUID problem_id FK
        TEXT input_data
        TEXT expected_output
        BOOLEAN is_hidden
    }
    submissions {
        UUID id PK
        UUID problem_id FK
        UUID user_id FK
        VARCHAR_20 language
        TEXT source_code
        submission_status status
        INT runtime_ms
        INT memory_kb
        TIMESTAMPTZ created_at
        JSONB test_results
        TEXT compile_output
    }
    ast_fingerprints {
        UUID id PK
        UUID submission_id FK
        UUID problem_id FK
        ast_tier tier
        JSONB hash_values_json
    }
    ai_feedback {
        UUID id PK
        UUID submission_id FK, UK
        VARCHAR_50 time_complexity
        VARCHAR_50 space_complexity
        JSONB logic_flaws
        TEXT optimization_hint
    }
```

## Ràng buộc toàn vẹn chính
- `users.email`: chỉ mục duy nhất `ix_users_email`.
- `classes.lecturer_id → users.id`: `ON DELETE RESTRICT`.
- `problems`: `time_limit_ms > 0`, `memory_limit_kb > 0`, `0.0 <= plagiarism_threshold <= 1.0`. Ngưỡng mặc định là `0.5` theo kết quả đo trong [`EVALUATION.md`](EVALUATION.md) (đổi ở Tuần 4, migration `0003`).
- `submissions.language`: `CHECK (language IN ('c', 'cpp', 'java', 'python'))`.
- `submissions.test_results`, `submissions.compile_output`: trống cho tới khi chấm xong (thêm ở Tuần 3, migration `0002`).
- `ast_fingerprints`: xóa theo `submissions` và `problems` (`ON DELETE CASCADE`).
- `ai_feedback.submission_id`: `UNIQUE` (`uq_ai_feedback_submission_id`), đảm bảo quan hệ `1 – 0..1`.

## Dữ liệu mẫu tất định (`seed_data.py` — `uuid5`)
Chạy lặp lại nhiều lần không sinh trùng bản ghi; cả 3 máy nhận chính xác cùng UUID:

| Thực thể | Số lượng | Chi tiết / UUID cố định |
| :--- | :---: | :--- |
| `users` | `4` | `admin@codementor.local` (`Admin@123`) · `lecturer@codementor.local` (`Lecturer@123`, ThS. Trần Thị Huệ) · `sv1@codementor.local` & `sv2@codementor.local` (`Student@123`) |
| `classes` | `1` | `Lập trình C++/Python nâng cao - K19` (`HK1_2026_2027`) |
| `problems` | `3` | `Tính tổng hai số nguyên (A + B)` · `Two Sum — Tìm cặp chỉ số có tổng bằng K` · `Kiểm tra số nguyên tố` |
| `test_cases` | `12` | Mỗi bài gồm `2` test công khai (`is_hidden=false`) + `2` test ẩn (`is_hidden=true`) |
