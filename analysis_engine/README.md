# Analysis Engine — AST (Tree-sitter + Winnowing) & LLM Service

Thư mục khung trên nhánh `main` — đã đồng bộ theo `Bao_cao_KLTN_CodeMentor_AI_Phan_1_va_2.docx` và `Huong_dan_2_Sau_khi_chia_nhanh_va_Phoi_hop_nhom-v3.docx`.

## Phụ trách (Tuần 2 – Tuần 4)
- **Nguyễn Văn Tâm** — nhánh riêng duy nhất: `dev/tam` (commit theo từng tuần `week1` → `week4`).

## Phạm vi kỹ thuật (khớp Chương 1 §1.5–1.6 & Chương 2)
1. **Dịch vụ AST chống đạo văn (`ASTPlagiarismService`):**
   - Tree-sitter đa ngôn ngữ (`c`, `cpp`, `java`, `python`), loại bỏ comment / khoảng trắng / boilerplate.
   - Chuẩn hóa định danh (`ID`, `FUNC`, `NUM`), băm dấu vân tay Winnowing, so sánh Jaccard với `problems.plagiarism_threshold`.
   - Đối chiếu kho 3 tầng lưu trong bảng `ast_fingerprints` (`hash_values_json` kiểu `JSONB`, `tier` kiểu `ENUM`): `same_class`, `historical` (ẩn danh), `seed`.
2. **Dịch vụ LLM Socratic (`LLMMentorService`):**
   - Google Gemini API (ưu tiên, `LLM_PROVIDER=gemini`) hoặc Qwen2.5-Coder qua Ollama (dự phòng / chạy cục bộ, `LLM_PROVIDER=ollama`).
   - Context-aware Prompting từ 4 nguồn: đề bài/ràng buộc + mã nguồn + log test-case thật + tóm tắt cấu trúc AST.
   - Cache kết quả trên Redis theo AST hash (`opt Cache Hit / Cache Miss`), validate JSON Schema (`logic_flaws: list[str]`), lọc chặn code lời giải hoàn chỉnh, lưu bảng `ai_feedback` (`1–0..1`).

## Các tệp

| Tệp | Việc |
|---|---|
| `languages.py` | Đọc mã nguồn bằng Tree-sitter |
| `boilerplate.py` | Nhận ra mã khung: hàm `main`, nhập và in dữ liệu |
| `normalizer.py` | Chuyển cây cú pháp thành chuỗi token cấu trúc |
| `winnowing.py` | Dấu vân tay, độ giống Jaccard, dòng trùng nhau |
| `plagiarism.py` | `ASTPlagiarismService`: so trên kho 3 tầng |
| `structure.py` | Tóm tắt cấu trúc và `ast_hash` cho trợ giảng LLM |
| `prompt.py`, `feedback.py` | Lời nhắc Socratic, khuôn JSON và bộ lọc lời giải |
| `llm.py` | Gọi Gemini, dự phòng Qwen2.5-Coder qua Ollama |
| `evaluation/` | Bộ bài mẫu, phép đo Precision và Recall, công cụ thử lời nhắc |

Gói này không biết tới CSDL hay Redis. Phần nối với hệ thống nằm ở `backend/app/services/`: `corpus.py` (kho 3 tầng), `llm_mentor.py` (`LLMMentorService`), `llm_store.py` (cấu hình, hạn mức, bộ nhớ đệm).

Cách làm và lý do chọn: [`docs/ANALYSIS_ENGINE.md`](../docs/ANALYSIS_ENGINE.md). Kết quả đo: [`docs/EVALUATION.md`](../docs/EVALUATION.md).

## Chạy thử

Đứng ở thư mục gốc của kho:

```powershell
pip install -r analysis_engine/requirements.txt -r backend/requirements.txt
python -m pytest analysis_engine/tests
python -m analysis_engine bai_a.py bai_b.py
python -m analysis_engine.evaluation
python -m analysis_engine.evaluation.prompt_check   # cần GEMINI_API_KEY
```
