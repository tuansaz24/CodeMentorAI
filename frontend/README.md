# Frontend — CodeMentor AI (React / Next.js + Tailwind CSS + Monaco Editor)

Thư mục này được giữ làm khung nền tảng trên nhánh `main` ở **Giai đoạn 1**.

## Phụ trách (Giai đoạn 2)
- **Trần Đức Long** — các nhánh: `feat/auth-crud`, `feat/monaco-editor`, `feat/plagiarism-ui`.

## Hợp đồng API mẫu để dựng giao diện song song
Backend đã mở sẵn endpoint mock tại `GET http://localhost:8000/api/v1/submissions/mock` trả đúng cấu trúc JSON đã chốt:

```json
{
  "submission_id": 101,
  "status": "WA",
  "runtime_ms": 42,
  "memory_kb": 12400,
  "plagiarism": {
    "max_similarity": 0.82,
    "matched_submission_id": 45,
    "tier": "historical"
  },
  "ai_feedback": {
    "time_complexity": "O(n^2)",
    "space_complexity": "O(1)",
    "logic_flaws": "Chưa xét trường hợp biên n = 0.",
    "optimization_hint": "Thử dùng Hash Map để giảm độ phức tạp xuống O(n)."
  }
}
```
