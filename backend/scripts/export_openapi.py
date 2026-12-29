"""Xuất docs/openapi.json từ ứng dụng FastAPI.

Chạy lại sau khi thêm/sửa endpoint, hoặc khi Git báo xung đột ở docs/openapi.json lúc gộp nhánh
(giữ bên nào cũng được, rồi chạy script này để sinh lại file đúng):

    cd backend
    .\\.venv\\Scripts\\python.exe scripts\\export_openapi.py
"""
import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app

OUTPUT = BACKEND_DIR.parent / "docs" / "openapi.json"


def main() -> None:
    text = json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n"
    OUTPUT.write_text(text, encoding="utf-8", newline="\n")
    print(f"Đã ghi {OUTPUT} ({len(app.openapi()['paths'])} đường dẫn)")


if __name__ == "__main__":
    main()
