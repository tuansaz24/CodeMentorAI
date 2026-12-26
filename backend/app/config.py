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
    APP_VERSION: str = "0.1.0-phase1"

    DB_URL: str = os.getenv(
        "DB_URL",
        "postgresql+psycopg://admin:password123@localhost:5432/codementor",
    )
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    LLM_MODEL: str = os.getenv("LLM_MODEL", "gemini-2.5-flash")

    JWT_SECRET: str = os.getenv("JWT_SECRET", "change-this-secret-in-local-env")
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
