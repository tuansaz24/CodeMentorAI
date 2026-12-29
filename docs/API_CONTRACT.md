# Hợp đồng Giao tiếp API (API Contract) — CodeMentor AI

Đồng bộ 100% với **Báo cáo KLTN (`§1.6.4`, `Bảng 2.13`, `Bảng 2.14`)** và [`docs/openapi.json`](openapi.json) (dùng để import thẳng vào **Postman** / **Thunder Client**).

- **Base URL cục bộ:** `http://localhost:8000`
- **Swagger UI:** `http://localhost:8000/docs`
- **Tiền tố chuẩn:** `/api/...` *(không dùng `/v1/`)*
- **Xác thực:** Mọi endpoint nghiệp vụ (trừ `POST /api/auth/login`) yêu cầu header `Authorization: Bearer <JWT>` và kiểm tra vai trò RBAC (`admin` / `lecturer` / `student`).

## 1. Endpoint nền tảng (hoạt động ngay ở Tuần 1)

| Phương thức | Endpoint | Mục đích |
| :---: | :--- | :--- |
| `GET` | `/health` | Kiểm tra kết nối PostgreSQL 16 (`database`) và Redis 7 (`redis`). |
| `GET` | `/api/problems` | Đọc danh sách bài tập mẫu từ PostgreSQL (chỉ trả `sample_tests` công khai, **không** trả test ẩn). |
| `GET` | `/api/submissions/mock` | Trả JSON mẫu chuẩn hợp đồng (`UUID` + `logic_flaws: list[str]`) để Frontend dựng UI song song. |

## 2. Danh mục 12 RESTful API cốt lõi (`Bảng 2.14`)

| STT | Phương thức | Endpoint | Quyền truy cập | Nhánh riêng | Chức năng chính |
| :-: | :---: | :--- | :---: | :--- | :--- |
| 1 | `POST` | `/api/auth/login` | Công khai | `dev/long` | Xác thực email/mật khẩu và cấp phát JWT Token + `role`. |
| 2 | `GET` | `/api/auth/me` | SV / GV / Admin | `dev/long` | Lấy thông tin tài khoản hiện tại từ JWT. |
| 3 | `GET` / `POST` | `/api/classes` | GV / Admin | `dev/long` | Xem danh sách hoặc tạo mới lớp học theo học kỳ. |
| 4 | `POST` | `/api/classes/{id}/problems` | GV / Admin | `dev/long` | Tạo bài tập kèm `time_limit_ms`, `memory_limit_kb`, `plagiarism_threshold`. |
| 5 | `POST` | `/api/problems/{id}/test-cases` | GV / Admin | `dev/long` | Thêm bộ test-case công khai hoặc ẩn (`is_hidden`). |
| 6 | `POST` | `/api/problems/{id}/seed-code` | GV / Admin | `dev/tam` | Nạp mã nguồn tham chiếu và lưu AST fingerprint tầng `seed`. |
| 7 | `POST` | `/api/submissions` | Sinh viên | `dev/tuan` | Nộp code, lưu `PENDING`, đẩy job Redis (`LPUSH`), trả **`202 Accepted`**. |
| 8 | `GET` | `/api/submissions/{id}` | SV (chủ) / GV | `dev/tuan` | Lấy trạng thái chấm, `runtime_ms`, `memory_kb` và kết quả test công khai. |
| 9 | `POST` | `/api/problems/{id}/plagiarism/scan` | Giảng viên | `dev/tam` | Quét AST 3 tầng và trả ma trận điểm Jaccard (Heatmap + highlight). |
| 10 | `GET` | `/api/submissions/{id}/ai-feedback` | SV (chủ) / GV | `dev/tam` | Lấy nhận xét Big-O, `logic_flaws` (`list[str]`) và gợi ý Socratic (cache Redis theo AST Hash). |
| 11 | `GET` / `PUT` | `/api/admin/sandbox-config` | Admin | `dev/tuan` | Đọc và cập nhật giới hạn CPU, RAM, timeout, `pids-limit`. |
| 12 | `GET` / `PUT` | `/api/admin/llm-quota` | Admin | `dev/tam` | Quản lý provider (`gemini` / `ollama`), API key và hạn mức quota LLM. |

### 2.1. Endpoint bổ sung của `dev/long`

12 endpoint trên giữ nguyên đường dẫn, tham số và các trường trả về. Để có đủ thao tác xem, sửa, xóa mà use case Bảng 2.1, 2.2, 2.6 yêu cầu, nhánh `dev/long` thêm:

| Phương thức | Endpoint | Quyền truy cập | Chức năng chính |
| :---: | :--- | :---: | :--- |
| `GET` / `PUT` / `DELETE` | `/api/classes/{id}` | GV phụ trách / Admin | Xem, sửa, xóa lớp. Lớp đã có bài nộp thì `DELETE` trả `409`, cần `?force=true`. |
| `GET` | `/api/classes/{id}/stats` | GV phụ trách / Admin | Thống kê bài nộp theo bài tập và trạng thái chấm. |
| `GET` | `/api/classes/{id}/problems` | GV phụ trách / Admin | Danh sách bài tập của một lớp. |
| `GET` | `/api/problems/{id}` | SV / GV / Admin | Đề bài và test công khai (không trả nội dung test ẩn). |
| `PUT` / `DELETE` | `/api/problems/{id}` | GV phụ trách / Admin | Sửa, xóa bài tập (`409` nếu đã có bài nộp, như trên). |
| `GET` | `/api/problems/{id}/test-cases` | GV phụ trách / Admin | Toàn bộ test-case, kể cả test ẩn. |
| `PUT` / `DELETE` | `/api/test-cases/{id}` | GV phụ trách / Admin | Sửa, xóa một test-case. |
| `GET` | `/api/submissions` | SV (bài của mình) / GV / Admin | Lịch sử nộp bài; lọc theo `problem_id`, `class_id`, `status`, có `limit` và `offset`. |
| `GET` | `/api/submissions/{id}/source` | SV (chủ) / GV phụ trách / Admin | Mã nguồn đã nộp. |
| `GET` | `/api/me/progress` | Sinh viên | Tiến độ từng bài tập của sinh viên đang đăng nhập. |
| `GET` / `POST` | `/api/admin/users` | Admin | Danh sách tài khoản, tạo tài khoản. |
| `PUT` | `/api/admin/users/{id}` | Admin | Đổi họ tên, vai trò, mật khẩu; khóa hoặc mở khóa. |

**Dùng chung cho cả ba nhánh.** `backend/app/deps.py` có sẵn `require_roles(...)`, `get_managed_class`, `get_managed_problem` và `get_readable_submission`. Nhánh nào viết endpoint mới thì gọi các hàm này thay vì tự kiểm tra JWT.

**Mã lỗi.** `401` chưa đăng nhập hoặc token hết hạn, `403` sai quyền, `404` không có dữ liệu, `409` thao tác xung đột với dữ liệu đang có, `422` dữ liệu gửi lên chưa hợp lệ, `429` hết lượt gọi AI trong ngày, `503` dịch vụ AI đang bận hoặc không kết nối được.

**Sau khi thêm hoặc sửa endpoint**, chạy `python scripts/export_openapi.py` trong `backend/` để sinh lại `docs/openapi.json`. Khi Git báo xung đột ở file này lúc gộp nhánh cũng chạy lại lệnh đó.

### 2.2. Nộp bài và kết quả từng test

`POST /api/submissions` trả `202` ngay sau khi lưu bài, việc chấm chạy ở tiến trình khác. Mã nguồn dài tối đa 65 536 ký tự. Bài tập chưa có test-case nào thì trả `409`.

`GET /api/submissions/{id}` trả các trường ở mục 3, thêm hai trường sau. Cả hai là `null` khi bài còn `PENDING`.

- `plagiarism` là bài giống nhất trong cả ba tầng, **chỉ giảng viên và admin nhận được, sinh viên luôn nhận `null`**. Biết điểm này thì sinh viên có thể sửa rồi nộp lại nhiều lần cho tới khi vừa lọt dưới ngưỡng cảnh báo. Trường này cũng là `null` khi bài lỗi biên dịch, quá ngắn, hoặc chưa có bài nào để so.
- `ai_feedback` là nhận xét đã lưu. Chưa ai hỏi thì là `null`, gọi `GET /api/submissions/{id}/ai-feedback` để hỏi mô hình.

```json
{
  "compile_output": "main.c:4:5: error: expected ';' before 'return'",
  "test_results": [
    {
      "index": 1, "is_hidden": false, "status": "AC", "runtime_ms": 12, "memory_kb": 9000,
      "input_data": "3 5\n", "expected_output": "8\n", "actual_output": "8\n"
    },
    {
      "index": 3, "is_hidden": true, "status": "WA", "runtime_ms": 14, "memory_kb": 9100,
      "input_data": null, "expected_output": null, "actual_output": null
    }
  ]
}
```

- `index` đánh số từ 1, theo đúng thứ tự trong `GET /api/problems/{id}/test-cases` (công khai trước, ẩn sau).
- Test ẩn luôn có `input_data`, `expected_output`, `actual_output` là `null`.
- `compile_output` chỉ có khi `status` là `CE`, lúc đó `test_results` là `null`.
- `runtime_ms` là thời gian CPU. Test chưa kịp chạy vì bài đã dùng hết tổng thời gian chấm thì là `TLE` với `runtime_ms` `null`.
- Dữ liệu vào, đáp án và phần in ra dài quá 4 000 ký tự được cắt bớt.
- Với bài chạy lỗi, `actual_output` kèm lý do dừng, ví dụ `[Chương trình bị dừng vì SIGSEGV: …]`.

### 2.3. Dữ liệu trả về của `POST /api/problems/{id}/plagiarism/scan`

Ma trận cần tên và mã nguồn của từng bài để ghi nhãn hàng, cột và tô dòng trùng, nên ngoài `problem_id`, `threshold`, `pairs` còn có `entries` và `skipped`:

```json
{
  "problem_id": "…",
  "threshold": 0.5,
  "entries": [
    { "submission_id": "a…", "label": "Đỗ Khánh Linh", "language": "python", "tier": "same_class", "source_code": "…" },
    { "submission_id": "b…", "label": "Khóa trước 1", "language": "python", "tier": "historical", "source_code": "…" }
  ],
  "pairs": [
    { "submission_a": "a…", "submission_b": "b…", "similarity": 0.96, "tier": "historical", "matched_lines": [[1, 1], [2, 2]] }
  ],
  "skipped": [
    { "submission_id": "c…", "label": "Vương Hải Nam", "reason": "Bài lỗi biên dịch nên không phân tích được đầy đủ." }
  ]
}
```

- `pairs` có đủ mọi cặp trong lớp, kể cả cặp giống nhau rất ít. Với khóa trước và mã mẫu thì mỗi sinh viên chỉ kèm bài giống nhất.
- `submission_a` luôn là bài của sinh viên trong lớp. Mỗi phần tử của `matched_lines` là `[dòng của a, dòng của b]`, đếm từ 1.
- Tầng `historical` gồm bài của lớp khác và khóa trước, đều ẩn danh: `label` chỉ ghi "Lớp khác 1" hoặc "Khóa trước 1", và mã nguồn bỏ hết chú thích vì chú thích hay chứa họ tên, mã sinh viên. Hai lớp ra cùng một bài tập khi **tên bài tập trùng nhau**.
- `skipped` là các bài không so được (lỗi biên dịch, quá ngắn) kèm lý do để hiện cho giảng viên.

`POST /api/problems/{id}/seed-code` trả `{"submission_id": "…"}`. Mã mẫu dài tối đa 65 536 ký tự; chọn nhầm ngôn ngữ thì trả `422` kèm tên ngôn ngữ đúng.

### 2.4. Trợ giảng AI

`GET /api/submissions/{id}/ai-feedback` trả đúng khuôn `ai_feedback` ở mục 3. Lần gọi đầu có thể mất vài giây vì phải hỏi mô hình, các lần sau đọc lại từ CSDL.

| Mã | Khi nào |
| :---: | :--- |
| `409` | Bài còn `PENDING`. |
| `429` | Hết hạn mức gọi mô hình trong ngày. |
| `503` | Cả hai mô hình đều không trả lời, hoặc mất Redis. |

`GET /api/admin/llm-quota` trả cấu hình đang dùng. `updated_at` là `null` khi chưa ai lưu cấu hình, tức là đang dùng giá trị trong `.env`.

```json
{
  "provider": "gemini", "model": "gemini-3.5-flash-lite", "daily_limit": 500,
  "api_key_masked": "****9876", "used_today": 12, "updated_at": "2026-12-29T07:15:00Z"
}
```

`PUT /api/admin/llm-quota` nhận `provider`, `model`, `daily_limit` và `api_key` (bỏ trống thì giữ khóa cũ). Khóa hoặc tên mô hình không dùng được thì trả `422` kèm lý do và giữ cấu hình cũ.

### 2.5. Cấu hình máy chấm

`GET /api/admin/sandbox-config` trả cấu hình đang dùng, `PUT` nhận bốn trường đầu. Cấu hình mới có hiệu lực từ bài chấm kế tiếp, không cần khởi động lại worker. `updated_at` là `null` khi chưa ai lưu cấu hình, tức là đang dùng giá trị trong `.env`.

```json
{ "cpu_limit": 1.0, "memory_limit_mb": 512, "timeout_ms": 10000, "pids_limit": 64, "updated_at": "2026-12-29T07:15:00Z" }
```

| Trường | Khoảng cho phép |
| :--- | :--- |
| `cpu_limit` | 0,5 – 8 nhân, và không quá số nhân của máy chấm |
| `memory_limit_mb` | 256 – 4096 MB, và nhân với số bài chấm cùng lúc thì không quá RAM của máy chấm |
| `timeout_ms` | 1 000 – 30 000 ms |
| `pids_limit` | 32 – 512 |

Ngoài khoảng này thì trả `422` kèm lý do và **giữ nguyên cấu hình cũ** (Bảng 2.6, luồng A2). Máy chấm có bao nhiêu nhân và RAM là do worker đang chạy tự báo lên. Mất Redis thì trả `503`.

## 3. JSON mẫu chuẩn (`GET /api/submissions/mock`)

```json
{
  "submission_id": "11111111-1111-4111-8111-111111111101",
  "status": "WA",
  "runtime_ms": 42,
  "memory_kb": 12400,
  "plagiarism": {
    "max_similarity": 0.82,
    "matched_submission_id": "11111111-1111-4111-8111-111111111045",
    "tier": "historical"
  },
  "ai_feedback": {
    "time_complexity": "O(n^2)",
    "space_complexity": "O(1)",
    "logic_flaws": [
      "Hai vòng lặp lồng nhau khiến chương trình dễ vượt quá giới hạn thời gian (TLE) khi N lớn.",
      "Chưa kiểm tra nguy cơ tràn kiểu số nguyên khi cộng dồn giá trị lớn."
    ],
    "optimization_hint": "Nếu bạn ghi nhớ các phần tử đã duyệt qua bằng một cấu trúc tra cứu nhanh, liệu bạn có thể loại bỏ vòng lặp bên trong không?"
  }
}
```
