# Frontend — CodeMentor AI (React / Next.js + Tailwind CSS + Monaco Editor)

Thư mục khung trên nhánh `main` — đã đồng bộ theo `Bao_cao_KLTN_CodeMentor_AI_Phan_1_va_2.docx` và `Huong_dan_2_Sau_khi_chia_nhanh_va_Phoi_hop_nhom-v3.docx`.

## Phụ trách (Tuần 2 – Tuần 4)
- **Trần Đức Long** — nhánh riêng duy nhất: `dev/long` (commit theo từng tuần `week1` → `week4`).

## Hợp đồng API (Bảng 2.14 — không dùng tiền tố `/v1/`)
Mọi endpoint nghiệp vụ (trừ `POST /api/auth/login`) dùng header `Authorization: Bearer <JWT>`.
Xem danh sách đầy đủ 12 endpoint tại Swagger UI `http://localhost:8000/docs`.

## JSON mẫu đồng bộ báo cáo (`GET http://localhost:8000/api/submissions/mock`)
ID dùng kiểu `UUID` và `ai_feedback.logic_flaws` dùng mảng chuỗi JSON (`list[str]`) khớp §1.6.4 & Bảng 2.13:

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
