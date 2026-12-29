import os
from pathlib import Path

from dotenv import load_dotenv

# Tự động nạp file .env ở thư mục gốc monorepo (codementor-ai/.env) nếu tồn tại
ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)


class Settings:
    APP_NAME: str = "CodeMentor AI API"
    APP_VERSION: str = "0.2.0-synced"

    DB_URL: str = os.getenv(
        "DB_URL",
        "postgresql+psycopg://admin:password123@localhost:5432/codementor",
    )
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # LLM Service: ưu tiên Google Gemini API, dự phòng Qwen2.5-Coder qua Ollama
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-3.5-flash-lite")
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "qwen2.5-coder")
    LLM_DAILY_LIMIT: int = int(os.getenv("LLM_DAILY_LIMIT", "500"))

    # Giới hạn ban đầu của container chấm bài, lý do chọn các số này nằm trong docs/SANDBOX.md
    SANDBOX_DEFAULT_CPU: float = float(os.getenv("SANDBOX_DEFAULT_CPU", "1"))
    SANDBOX_DEFAULT_MEMORY_MB: int = int(os.getenv("SANDBOX_DEFAULT_MEMORY_MB", "512"))
    SANDBOX_DEFAULT_TIMEOUT_MS: int = int(os.getenv("SANDBOX_DEFAULT_TIMEOUT_MS", "10000"))
    SANDBOX_DEFAULT_PIDS_LIMIT: int = int(os.getenv("SANDBOX_DEFAULT_PIDS_LIMIT", "64"))

    # Số bài một worker chấm cùng lúc
    JUDGE_CONCURRENCY: int = int(os.getenv("JUDGE_CONCURRENCY", "2"))

    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-this-secret-in-your-local-env")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip()
    ]


settings = Settings()
