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

*(Ở Tuần 1 các endpoint Tuần 2–4 trả `501 Not Implemented` kèm tên nhánh phụ trách.)*

| STT | Phương thức | Endpoint | Quyền truy cập | Nhánh Giai đoạn 2 | Chức năng chính |
| :-: | :---: | :--- | :---: | :--- | :--- |
| 1 | `POST` | `/api/auth/login` | Công khai | `feat/auth-crud` | Xác thực email/mật khẩu và cấp phát JWT Token + `role`. |
| 2 | `GET` | `/api/auth/me` | SV / GV / Admin | `feat/auth-crud` | Lấy thông tin tài khoản hiện tại từ JWT. |
| 3 | `GET` / `POST` | `/api/classes` | GV / Admin | `feat/auth-crud` | Xem danh sách hoặc tạo mới lớp học theo học kỳ. |
| 4 | `POST` | `/api/classes/{id}/problems` | GV / Admin | `feat/auth-crud` | Tạo bài tập kèm `time_limit_ms`, `memory_limit_kb`, `plagiarism_threshold`. |
| 5 | `POST` | `/api/problems/{id}/test-cases` | GV / Admin | `feat/auth-crud` | Thêm bộ test-case công khai hoặc ẩn (`is_hidden`). |
| 6 | `POST` | `/api/problems/{id}/seed-code` | GV / Admin | `feat/ast-engine` | Nạp mã nguồn tham chiếu và lưu AST fingerprint tầng `seed`. |
| 7 | `POST` | `/api/submissions` | Sinh viên | `feat/redis-queue` | Nộp code, lưu `PENDING`, đẩy job Redis (`LPUSH`), trả **`202 Accepted`**. |
| 8 | `GET` | `/api/submissions/{id}` | SV (chủ) / GV | `feat/redis-queue` | Lấy trạng thái chấm, `runtime_ms`, `memory_kb` và kết quả test công khai. |
| 9 | `POST` | `/api/problems/{id}/plagiarism/scan` | Giảng viên | `feat/ast-engine` | Quét AST 3 tầng và trả ma trận điểm Jaccard (Heatmap + highlight). |
| 10 | `GET` | `/api/submissions/{id}/ai-feedback` | SV (chủ) / GV | `feat/llm-feedback` | Lấy nhận xét Big-O, `logic_flaws` (`list[str]`) và gợi ý Socratic (cache Redis theo AST Hash). |
| 11 | `GET` / `PUT` | `/api/admin/sandbox-config` | Admin | `feat/docker-sandbox` | Đọc và cập nhật giới hạn CPU, RAM, timeout, `pids-limit`. |
| 12 | `GET` / `PUT` | `/api/admin/llm-quota` | Admin | `feat/llm-feedback` | Quản lý provider (`gemini` / `ollama`), API key và hạn mức quota LLM. |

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
