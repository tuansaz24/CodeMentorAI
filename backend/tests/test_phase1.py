import os
import sys
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

EXPECTED_TABLES = {
    "users": {"id", "full_name", "email", "password_hash", "role"},
    "classes": {"id", "name", "lecturer_id", "semester"},
    "problems": {
        "id",
        "class_id",
        "title",
        "description",
        "time_limit_ms",
        "memory_limit_kb",
        "plagiarism_threshold",
    },
    "test_cases": {"id", "problem_id", "input_data", "expected_output", "is_hidden"},
    "submissions": {
        "id",
        "problem_id",
        "user_id",
        "language",
        "source_code",
        "status",
        "runtime_ms",
        "memory_kb",
        "created_at",
    },
    "ast_fingerprints": {
        "id",
        "submission_id",
        "problem_id",
        "tier",
        "hash_values_json",
    },
    "ai_feedback": {
        "id",
        "submission_id",
        "time_complexity",
        "space_complexity",
        "logic_flaws",
        "optimization_hint",
    },
}


@pytest.fixture()
def migrated_db_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    db_path = tmp_path / "test_codementor.db"
    db_url = f"sqlite:///{db_path.as_posix()}"
    monkeypatch.setenv("DB_URL", db_url)

    from app import config

    monkeypatch.setattr(config.settings, "DB_URL", db_url)

    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)

    cwd_prev = os.getcwd()
    os.chdir(BACKEND_DIR)
    try:
        command.upgrade(alembic_cfg, "head")
    finally:
        os.chdir(cwd_prev)
    return db_url


def test_alembic_creates_exact_7_tables_and_columns(migrated_db_url: str) -> None:
    engine = create_engine(migrated_db_url)
    inspector = inspect(engine)
    table_names = set(inspector.get_table_names()) - {"alembic_version"}

    assert table_names == set(EXPECTED_TABLES.keys())
    for table_name, expected_cols in EXPECTED_TABLES.items():
        actual_cols = {col["name"] for col in inspector.get_columns(table_name)}
        assert actual_cols == expected_cols, f"Lệch cột ở bảng {table_name}: {actual_cols}"
    engine.dispose()


def test_alembic_downgrade_and_reupgrade(migrated_db_url: str) -> None:
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", migrated_db_url)

    cwd_prev = os.getcwd()
    os.chdir(BACKEND_DIR)
    try:
        command.downgrade(alembic_cfg, "base")
        engine = create_engine(migrated_db_url)
        assert set(inspect(engine).get_table_names()) - {"alembic_version"} == set()
        engine.dispose()

        command.upgrade(alembic_cfg, "head")
        engine = create_engine(migrated_db_url)
        assert set(inspect(engine).get_table_names()) - {"alembic_version"} == set(
            EXPECTED_TABLES.keys()
        )
        engine.dispose()
    finally:
        os.chdir(cwd_prev)


def test_seed_data_is_idempotent_and_matches_phase1_spec(migrated_db_url: str) -> None:
    from app.models import ClassRoom, Problem, TestCase, User
    from app.security import verify_password
    from app.seed_data import seed_database

    engine = create_engine(migrated_db_url)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        seed_database(db)
        # Chạy lần 2 để kiểm chứng idempotent
        seed_database(db)

        users = db.scalars(select(User)).all()
        assert len(users) == 4
        roles = [u.role for u in users]
        assert roles.count("admin") == 1
        assert roles.count("lecturer") == 1
        assert roles.count("student") == 2

        admin = db.scalar(select(User).where(User.email == "admin@codementor.local"))
        assert admin is not None and verify_password("Admin@123", admin.password_hash)

        assert len(db.scalars(select(ClassRoom)).all()) == 1
        problems = db.scalars(select(Problem)).all()
        assert len(problems) == 3

        test_cases = db.scalars(select(TestCase)).all()
        assert len(test_cases) == 12
        assert any(tc.is_hidden for tc in test_cases)
        assert any(not tc.is_hidden for tc in test_cases)
    engine.dispose()


def test_fastapi_health_problems_and_mock_contract(migrated_db_url: str) -> None:
    from app.database import get_db
    from app.main import app
    from app.seed_data import seed_database

    engine = create_engine(migrated_db_url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    with Session() as db:
        seed_database(db)

    def override_get_db():
        with Session() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        client = TestClient(app)

        r_health = client.get("/health")
        assert r_health.status_code == 200
        assert r_health.json()["database"] == "connected"

        r_probs = client.get("/api/v1/problems")
        assert r_probs.status_code == 200
        data = r_probs.json()
        assert len(data) == 3
        for item in data:
            assert item["public_test_count"] == 2
            assert item["hidden_test_count"] == 2
            assert len(item["sample_tests"]) == 2

        r_mock = client.get("/api/v1/submissions/mock")
        assert r_mock.status_code == 200
        mock = r_mock.json()
        assert mock["submission_id"] == 101
        assert mock["status"] == "WA"
        assert mock["plagiarism"]["tier"] == "historical"
        assert set(mock["ai_feedback"].keys()) == {
            "time_complexity",
            "space_complexity",
            "logic_flaws",
            "optimization_hint",
        }
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
