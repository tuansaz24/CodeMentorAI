# Analysis Engine — AST (Tree-sitter + Winnowing) & LLM Service

Thư mục này được giữ làm khung nền tảng trên nhánh `main` ở **Giai đoạn 1**.

## Phụ trách (Giai đoạn 2)
- **Nguyễn Văn Tâm** — các nhánh: `feat/ast-engine`, `feat/llm-feedback`, `feat/eval-testing`.

## Phạm vi kỹ thuật
1. **Dịch vụ AST chống đạo văn:**
   - Tree-sitter đa ngôn ngữ (`c`, `cpp`, `java`, `python`), loại bỏ comment / khoảng trắng / boilerplate.
   - Chuẩn hóa định danh (`ID`, `FUNC`, `NUM`), băm dấu vân tay Winnowing, so sánh Jaccard.
   - Đối chiếu kho 3 tầng lưu trong bảng `ast_fingerprints`: `same_class`, `historical` (ẩn danh), `seed`.
2. **Dịch vụ LLM Socratic:**
   - Google Gemini API (ưu tiên, dùng `GEMINI_API_KEY` trong `.env`) hoặc Qwen2.5-Coder qua Ollama.
   - Context-aware Prompting + ràng buộc đầu ra JSON (`time_complexity`, `space_complexity`, `logic_flaws`, `optimization_hint`).
   - Lưu kết quả vào bảng `ai_feedback` và cache theo AST hash trên Redis.
