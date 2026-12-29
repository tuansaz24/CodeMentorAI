"""Script kiểm chứng nhanh toàn bộ nền tảng Tuần 1 trên PostgreSQL 16 + Redis 7 thật.

Chạy từ thư mục backend/:
    .\\.venv\\Scripts\\python.exe scripts\\verify_week1.py
"""
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from fastapi.testclient import TestClient
import redis as redis_lib
from sqlalchemy import inspect, select, text

from app.config import settings
from app.database import SessionLocal, engine
from app.main import app
from app.models import ClassRoom, Problem, TestCase, User
from app.seed_data import seed_database

EXPECTED_TABLES = {
    "users",
    "classes",
    "problems",
    "test_cases",
    "submissions",
    "ast_fingerprints",
    "ai_feedback",
}


def main() -> int:
    print("=== KIỂM CHỨNG TUẦN 1 (GIAI ĐOẠN 1) — CODEMENTOR AI ===")
    print(f"DB_URL:    {settings.DB_URL}")
    print(f"REDIS_URL: {settings.REDIS_URL}")

    # 1. PostgreSQL schema & ENUMs
    inspector = inspect(engine)
    tables = set(inspector.get_table_names()) - {"alembic_version"}
    assert tables == EXPECTED_TABLES, f"Lệch danh sách bảng: {tables}"
    print(f"[OK] Đủ 7 bảng cốt lõi: {sorted(tables)}")

    with engine.connect() as conn:
        if engine.dialect.name == "postgresql":
            enums = {
                row[0]
                for row in conn.execute(
                    text("SELECT typname FROM pg_type WHERE typtype = 'e'")
                )
            }
            expected_enums = {"user_role", "submission_status", "ast_tier"}
            assert expected_enums.issubset(enums), f"Thiếu ENUM: {expected_enums - enums}"
            print(f"[OK] Đủ 3 kiểu PostgreSQL ENUM: {sorted(expected_enums)}")

            uuid_count = conn.execute(
                text(
                    "SELECT count(*) FROM information_schema.columns "
                    "WHERE table_schema='public' AND column_name='id' "
                    "AND table_name <> 'alembic_version' AND data_type='uuid'"
                )
            ).scalar_one()
            assert uuid_count == 7, f"Kỳ vọng 7 cột id kiểu uuid, thực tế: {uuid_count}"
            print("[OK] Cả 7 bảng đều dùng khóa chính kiểu UUID")

            jsonb_cols = {
                (r[0], r[1])
                for r in conn.execute(
                    text(
                        "SELECT table_name, column_name FROM information_schema.columns "
                        "WHERE table_schema='public' AND data_type='jsonb'"
                    )
                )
            }
            expected_jsonb = {
                ("ast_fingerprints", "hash_values_json"),
                ("ai_feedback", "logic_flaws"),
            }
            assert expected_jsonb.issubset(jsonb_cols), f"Thiếu cột JSONB: {expected_jsonb - jsonb_cols}"
            print(f"[OK] Đủ cột JSONB: {sorted(expected_jsonb)}")

    # 2. Seed idempotency check
    with SessionLocal() as db:
        seed_database(db)
        counts = {
            "users": len(db.scalars(select(User)).all()),
            "classes": len(db.scalars(select(ClassRoom)).all()),
            "problems": len(db.scalars(select(Problem)).all()),
            "test_cases": len(db.scalars(select(TestCase)).all()),
        }
    assert counts == {"users": 4, "classes": 1, "problems": 3, "test_cases": 12}, f"Sai số dòng: {counts}"
    print(f"[OK] Dữ liệu mẫu idempotent khớp: {counts}")

    # 3. Redis ping
    r_client = redis_lib.from_url(settings.REDIS_URL, socket_connect_timeout=2, socket_timeout=2)
    try:
        assert r_client.ping() is True
    finally:
        r_client.close()
    print("[OK] Redis PING -> PONG")

    # 4. FastAPI live checks
    client = TestClient(app)
    health = client.get("/health").json()
    assert health["status"] == "ok" and health["database"] == "connected" and health["redis"] == "connected", health
    print(f"[OK] GET /health -> {health}")

    probs = client.get("/api/problems").json()
    assert len(probs) == 3
    assert all(p["public_test_count"] == 2 and p["hidden_test_count"] == 2 for p in probs)
    print(f"[OK] GET /api/problems -> {len(probs)} bài tập (mỗi bài 2 công khai, 2 ẩn)")

    mock = client.get("/api/submissions/mock").json()
    assert isinstance(mock["ai_feedback"]["logic_flaws"], list)
    print(f"[OK] GET /api/submissions/mock -> submission_id={mock['submission_id']}, status={mock['status']}")

    print("=== HOÀN TẤT KIỂM CHỨNG: TẤT CẢ ĐẠT (PASS) ===")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
