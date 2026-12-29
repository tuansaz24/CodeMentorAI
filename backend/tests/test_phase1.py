import json
import os
import sys
from pathlib import Path
from uuid import UUID

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, inspect, select
from sqlalchemy.exc import IntegrityError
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
        "test_results",
        "compile_output",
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

EXPECTED_CONTRACT_ROUTES = {
    ("/api/auth/login", "post"),
    ("/api/auth/me", "get"),
    ("/api/classes", "get"),
    ("/api/classes", "post"),
    ("/api/classes/{id}/problems", "post"),
    ("/api/problems/{id}/test-cases", "post"),
    ("/api/problems/{id}/seed-code", "post"),
    ("/api/submissions", "post"),
    ("/api/submissions/{id}", "get"),
    ("/api/problems/{id}/plagiarism/scan", "post"),
    ("/api/submissions/{id}/ai-feedback", "get"),
    ("/api/admin/sandbox-config", "get"),
    ("/api/admin/sandbox-config", "put"),
    ("/api/admin/llm-quota", "get"),
    ("/api/admin/llm-quota", "put"),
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


def test_seed_data_uuid_idempotent_and_jsonb_feedback(migrated_db_url: str) -> None:
    from app.models import AIFeedback, ClassRoom, Problem, Submission, TestCase, User
    from app.security import verify_password
    from app.seed_data import seed_database

    engine = create_engine(migrated_db_url)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        seed_database(db)
        seed_database(db)  # Idempotent check

        users = db.scalars(select(User)).all()
        assert len(users) == 4
        assert all(isinstance(u.id, UUID) for u in users)
        roles = [u.role for u in users]
        assert roles.count("admin") == 1
        assert roles.count("lecturer") == 1
        assert roles.count("student") == 2

        admin = db.scalar(select(User).where(User.email == "admin@codementor.local"))
        assert admin is not None and verify_password("Admin@123", admin.password_hash)

        assert len(db.scalars(select(ClassRoom)).all()) == 1
        problems = db.scalars(select(Problem)).all()
        assert len(problems) == 3
        assert all(isinstance(p.id, UUID) for p in problems)

        test_cases = db.scalars(select(TestCase)).all()
        assert len(test_cases) == 12
        assert any(tc.is_hidden for tc in test_cases)
        assert any(not tc.is_hidden for tc in test_cases)

        # Kiểm chứng logic_flaws lưu dạng JSON list[str]
        student = db.scalar(select(User).where(User.email == "sv1@codementor.local"))
        sub = Submission(
            problem_id=problems[0].id,
            user_id=student.id,
            language="python",
            source_code="print(sum(map(int, input().split())))",
            status="AC",
            runtime_ms=15,
            memory_kb=9200,
        )
        db.add(sub)
        db.flush()
        fb = AIFeedback(
            submission_id=sub.id,
            time_complexity="O(1)",
            space_complexity="O(1)",
            logic_flaws=["Chưa kiểm tra đầu vào trống."],
            optimization_hint="Bạn có thể thử xử lý trường hợp ngoại lệ khi đọc dữ liệu không?",
        )
        db.add(fb)
        db.commit()
        db.refresh(fb)
        assert isinstance(fb.logic_flaws, list) and len(fb.logic_flaws) == 1
    engine.dispose()


def test_fastapi_live_endpoints_and_table_2_14_contract(migrated_db_url: str) -> None:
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
        h_json = r_health.json()
        assert h_json["database"] == "connected"
        assert h_json["redis"] in {"connected", "unavailable"}

        r_probs = client.get("/api/problems")
        assert r_probs.status_code == 200
        data = r_probs.json()
        assert len(data) == 3
        for item in data:
            UUID(item["id"])  # valid UUID string
            UUID(item["class_id"])
            assert item["public_test_count"] == 2
            assert item["hidden_test_count"] == 2
            assert len(item["sample_tests"]) == 2
            # Đảm bảo không rò rỉ test ẩn qua endpoint công khai
            for tc in item["sample_tests"]:
                assert set(tc.keys()) == {"id", "input_data", "expected_output"}

        r_mock = client.get("/api/submissions/mock")
        assert r_mock.status_code == 200
        mock = r_mock.json()
        UUID(mock["submission_id"])
        UUID(mock["plagiarism"]["matched_submission_id"])
        assert mock["status"] == "WA"
        assert mock["plagiarism"]["tier"] == "historical"
        assert isinstance(mock["ai_feedback"]["logic_flaws"], list)
        assert len(mock["ai_feedback"]["logic_flaws"]) == 2

        # Kiểm chứng đủ 12 API (15 tổ hợp path+method) từ Bảng 2.14 trong OpenAPI
        openapi = client.get("/openapi.json").json()
        registered = {
            (path, method)
            for path, ops in openapi["paths"].items()
            for method in ops.keys()
            if method in {"get", "post", "put", "delete", "patch"}
        }
        missing = EXPECTED_CONTRACT_ROUTES - registered
        assert not missing, f"Thiếu route Bảng 2.14: {missing}"
        # Kiểm chứng POST /api/submissions khai báo mã 202 Accepted
        assert "202" in openapi["paths"]["/api/submissions"]["post"]["responses"]
        # Kiểm chứng docs/openapi.json luôn khớp app.openapi()
        openapi_file = BACKEND_DIR.parent / "docs" / "openapi.json"
        if openapi_file.exists():
            saved = json.loads(openapi_file.read_text(encoding="utf-8"))
            assert saved == openapi, "docs/openapi.json bị lệch so với app.openapi()"
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_db_constraints_enforced(migrated_db_url: str) -> None:
    from app.models import AIFeedback, Problem, Submission, User
    from app.seed_data import seed_database

    engine = create_engine(migrated_db_url)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        seed_database(db)
        student = db.scalar(select(User).where(User.email == "sv1@codementor.local"))
        prob = db.scalars(select(Problem)).first()

        # Duplicate email
        db.add(
            User(
                full_name="Dup",
                email="sv1@codementor.local",
                password_hash="x",
                role="student",
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()

        # Invalid language
        db.add(
            Submission(
                problem_id=prob.id,
                user_id=student.id,
                language="ruby",
                source_code="puts 1",
                status="PENDING",
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()

        # Duplicate ai_feedback.submission_id (quan hệ 1-0..1)
        sub = Submission(
            problem_id=prob.id,
            user_id=student.id,
            language="python",
            source_code="print(1)",
            status="AC",
        )
        db.add(sub)
        db.flush()
        db.add(
            AIFeedback(
                submission_id=sub.id,
                time_complexity="O(1)",
                space_complexity="O(1)",
                logic_flaws=[],
                optimization_hint="OK",
            )
        )
        db.flush()
        db.add(
            AIFeedback(
                submission_id=sub.id,
                time_complexity="O(1)",
                space_complexity="O(1)",
                logic_flaws=[],
                optimization_hint="Dup",
            )
        )
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
    engine.dispose()
