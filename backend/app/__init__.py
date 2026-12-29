"""CodeMentor AI Backend package (Phase 1 foundation)."""
import sys
from pathlib import Path

# Máy chủ chạy từ thư mục backend/ nhưng dùng gói analysis_engine/ nằm ngay cạnh nó.
_ROOT_DIR = str(Path(__file__).resolve().parents[2])
if _ROOT_DIR not in sys.path:
    sys.path.append(_ROOT_DIR)
