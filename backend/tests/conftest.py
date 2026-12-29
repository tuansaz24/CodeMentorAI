"""Fixture dùng chung cho test API: CSDL sạch, dữ liệu mẫu và client đã đăng nhập theo vai trò.

Mặc định chạy trên SQLite trong bộ nhớ nên không cần Docker. Muốn chạy đúng bộ test này trên PostgreSQL 16 thật
thì tạo một CSDL RIÊNG cho kiểm thử (mỗi test xóa sạch dữ liệu trong đó) rồi đặt biến môi trường:

    $env:TEST_DB_URL = "postgresql+psycopg://admin:password123@localhost:5432/codementor_test"
"""
import os
import sys
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta, timezone
from pathlib import Path

import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

ACCOUNTS = {
    "admin": ("admin@codementor.local", "Admin@123"),
    "lecturer": ("lecturer@codementor.local", "Lecturer@123"),
    "sv1": ("sv1@codementor.local", "Student@123"),
    "sv2": ("sv2@codementor.local", "Student@123"),
}


@pytest.fixture()
def cheap_bcrypt(monkeypatch: pytest.MonkeyPatch) -> None:
    """Giảm số vòng băm khi test (12 → 4) để mỗi test không mất gần một giây chỉ để băm mật khẩu mẫu."""
    real_gensalt = bcrypt.gensalt
    monkeypatch.setattr(bcrypt, "gensalt", lambda rounds=12, prefix=b"2b": real_gensalt(4, prefix))


@pytest.fixture(scope="session")
def external_engine():
    """Engine tới CSDL kiểm thử thật (nếu có TEST_DB_URL): dựng bảng một lần cho cả lượt chạy."""
    from app.database import Base

    url = os.getenv("TEST_DB_URL")
    if not url:
        yield None
        return
    if "test" not in (make_url(url).database or ""):
        pytest.exit("TEST_DB_URL phải trỏ tới một CSDL có chữ 'test' trong tên, vì dữ liệu trong đó bị xóa hết.")
    engine = create_engine(url)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture()
def engine(external_engine):
    from app.database import Base

    if external_engine is not None:
        tables = ", ".join(t.name for t in Base.metadata.sorted_tables)
        with external_engine.begin() as conn:
            conn.execute(text(f"TRUNCATE {tables} CASCADE"))
        yield external_engine
        return
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db(engine, cheap_bcrypt) -> Iterator[Session]:
    from app.seed_data import seed_database

    with sessionmaker(bind=engine)() as session:
        seed_database(session)
        yield session


@pytest.fixture()
def client(engine, db) -> Iterator[TestClient]:
    from app.database import get_db
    from app.main import app

    factory = sessionmaker(bind=engine)

    def override_get_db():
        with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def as_user(client: TestClient) -> Callable[[str], dict[str, str]]:
    """Trả về header Authorization của một tài khoản mẫu: as_user("lecturer")."""

    def _login(who: str) -> dict[str, str]:
        email, password = ACCOUNTS[who]
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login


@pytest.fixture()
def add_submission(db) -> Callable:
    """Ghi thẳng một bài nộp đã chấm vào CSDL, vì endpoint nộp bài thuộc nhánh dev/tuan."""
    from app.models import Submission

    def _add(user, problem, source_code: str, status: str = "AC", language: str = "python", minutes: int = 0):
        submission = Submission(
            problem_id=problem.id,
            user_id=user.id,
            language=language,
            source_code=source_code,
            status=status,
            runtime_ms=10,
            memory_kb=9000,
            created_at=datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc) + timedelta(minutes=minutes),
        )
        db.add(submission)
        db.commit()
        return submission

    return _add
