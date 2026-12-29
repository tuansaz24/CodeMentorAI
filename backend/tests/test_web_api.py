"""Kiểm thử phần Web Full-stack (dev/long): đăng nhập, RBAC, CRUD, lịch sử, thống kê, tài khoản."""
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select

from app.config import settings
from app.models import ClassRoom, Problem, Submission, User
from app.models import TestCase as TestCaseRow


def user_of(db, email: str) -> User:
    return db.scalar(select(User).where(User.email == email))


def submit(db, email: str, problem: Problem, status: str = "AC", code: str = "print(1)", minutes: int = 0):
    """Ghi thẳng một bài nộp vào CSDL (endpoint nộp bài thuộc nhánh dev/tuan)."""
    sub = Submission(
        problem_id=problem.id,
        user_id=user_of(db, email).id,
        language="python",
        source_code=code,
        status=status,
        runtime_ms=10,
        memory_kb=9000,
        created_at=datetime(2026, 12, 1, 8, 0, tzinfo=timezone.utc) + timedelta(minutes=minutes),
    )
    db.add(sub)
    db.commit()
    return sub


@pytest.fixture()
def problem(db) -> Problem:
    return db.scalar(select(Problem).where(Problem.title.like("Two Sum%")))


@pytest.fixture()
def other_class(db) -> ClassRoom:
    """Lớp của một giảng viên khác, để kiểm tra chuyện lấn quyền giữa hai giảng viên."""
    from app.security import hash_password

    other = User(
        full_name="Giảng viên B",
        email="gvb@codementor.local",
        password_hash=hash_password("Lecturer@123"),
        role="lecturer",
    )
    db.add(other)
    db.flush()
    classroom = ClassRoom(name="Lớp của GV B", semester="HK1_2026_2027", lecturer_id=other.id)
    db.add(classroom)
    db.commit()
    return classroom


# --- Đăng nhập & JWT ---
def test_login_returns_token_role_and_user(client):
    r = client.post(
        "/api/auth/login", json={"email": "  Lecturer@CodeMentor.local ", "password": "Lecturer@123"}
    )
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer" and body["role"] == "lecturer"
    assert body["user"]["full_name"] == "ThS. Trần Thị Huệ"
    assert "password_hash" not in str(body)
    claims = jwt.decode(body["access_token"], settings.JWT_SECRET, algorithms=["HS256"])
    assert claims["sub"] == body["user"]["id"] and claims["role"] == "lecturer"


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "lecturer@codementor.local", "password": "sai"},
        {"email": "khong-co@codementor.local", "password": "Lecturer@123"},
        {"email": "", "password": ""},
    ],
)
def test_login_rejects_bad_credentials_with_same_message(client, payload):
    r = client.post("/api/auth/login", json=payload)
    assert r.status_code == 401
    assert r.json()["detail"] == "Email hoặc mật khẩu không đúng, hoặc tài khoản đã bị khóa."


def test_me_requires_valid_token(client, as_user):
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer rac"}).status_code == 401
    r = client.get("/api/auth/me", headers=as_user("sv1"))
    assert r.status_code == 200 and r.json()["role"] == "student"


def test_expired_or_forged_token_is_rejected(client, db):
    user = user_of(db, "admin@codementor.local")
    past = datetime.now(timezone.utc) - timedelta(minutes=1)
    expired = jwt.encode({"sub": str(user.id), "exp": past}, settings.JWT_SECRET, algorithm="HS256")
    forged = jwt.encode(
        {"sub": str(user.id), "role": "admin", "exp": past + timedelta(days=1)}, "x" * 40, algorithm="HS256"
    )
    unsigned = jwt.encode({"sub": str(user.id), "exp": past + timedelta(days=1)}, None, algorithm="none")
    for token in (expired, forged, unsigned):
        r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 401


# --- RBAC: mọi endpoint quản lý đều chặn khách và sinh viên ---
MANAGE_ENDPOINTS = [
    ("get", "/api/classes"),
    ("post", "/api/classes"),
    ("get", "/api/classes/{c}"),
    ("put", "/api/classes/{c}"),
    ("delete", "/api/classes/{c}"),
    ("get", "/api/classes/{c}/stats"),
    ("get", "/api/classes/{c}/problems"),
    ("post", "/api/classes/{c}/problems"),
    ("put", "/api/problems/{p}"),
    ("delete", "/api/problems/{p}"),
    ("get", "/api/problems/{p}/test-cases"),
    ("post", "/api/problems/{p}/test-cases"),
    ("put", "/api/test-cases/{t}"),
    ("delete", "/api/test-cases/{t}"),
    ("get", "/api/admin/users"),
    ("post", "/api/admin/users"),
    ("put", "/api/admin/users/{u}"),
]
VALID_BODIES = {
    "/api/classes": {"name": "Lớp mới", "semester": "HK2"},
    "/api/classes/{c}": {"name": "Đổi tên"},
    "/api/classes/{c}/problems": {"title": "Bài", "description": "Đề"},
    "/api/problems/{p}": {"title": "Đổi tên"},
    "/api/problems/{p}/test-cases": {"input_data": "1", "expected_output": "1"},
    "/api/test-cases/{t}": {"is_hidden": False},
    "/api/admin/users": {
        "full_name": "X",
        "email": "x@codementor.local",
        "password": "12345678",
        "role": "admin",
    },
    "/api/admin/users/{u}": {"role": "admin"},
}


@pytest.mark.parametrize(("method", "path"), MANAGE_ENDPOINTS)
def test_management_endpoints_block_guests_and_students(client, db, as_user, method, path):
    problem = db.scalars(select(Problem)).first()
    url = path.format(
        c=problem.class_id,
        p=problem.id,
        t=problem.test_cases[0].id,
        u=user_of(db, "sv1@codementor.local").id,
    )
    body = {"json": VALID_BODIES[path]} if method in {"post", "put"} else {}
    assert client.request(method, url, **body).status_code == 401
    assert client.request(method, url, headers=as_user("sv1"), **body).status_code == 403
    if path.startswith("/api/admin"):
        assert client.request(method, url, headers=as_user("lecturer"), **body).status_code == 403
    # Bị chặn thì dữ liệu phải còn nguyên
    db.expire_all()
    assert len(db.scalars(select(TestCaseRow)).all()) == 12
    assert len(db.scalars(select(User)).all()) == 4
    assert user_of(db, "sv1@codementor.local").role == "student"


# --- Lớp học ---
def test_lecturer_class_crud(client, as_user):
    h = as_user("lecturer")
    created = client.post("/api/classes", headers=h, json={"name": "  CTDL&GT  ", "semester": "HK2_2026_2027"})
    assert created.status_code == 200
    body = created.json()
    assert body["name"] == "CTDL&GT" and body["lecturer_name"] == "ThS. Trần Thị Huệ"
    assert body["problem_count"] == 0 and body["submission_count"] == 0

    renamed = client.put(f"/api/classes/{body['id']}", headers=h, json={"name": "CTDL nâng cao"})
    assert renamed.json()["name"] == "CTDL nâng cao" and renamed.json()["semester"] == "HK2_2026_2027"
    assert len(client.get("/api/classes", headers=h).json()) == 2

    assert client.delete(f"/api/classes/{body['id']}", headers=h).status_code == 204
    assert client.get(f"/api/classes/{body['id']}", headers=h).status_code == 404


@pytest.mark.parametrize("payload", [{}, {"name": "A"}, {"name": "   ", "semester": "HK1"}, {"name": "A" * 151, "semester": "HK1"}])
def test_create_class_validation(client, as_user, payload):
    assert client.post("/api/classes", headers=as_user("lecturer"), json=payload).status_code == 422


def test_lecturer_cannot_touch_other_lecturers_class(client, as_user, other_class):
    h = as_user("lecturer")
    url = f"/api/classes/{other_class.id}"
    assert client.get(url, headers=h).status_code == 403
    assert client.put(url, headers=h, json={"name": "Chiếm lớp"}).status_code == 403
    assert client.delete(url, headers=h).status_code == 403
    assert client.post(f"{url}/problems", headers=h, json={"title": "A", "description": "B"}).status_code == 403
    assert [c["name"] for c in client.get("/api/classes", headers=h).json()] == [
        "Lập trình C++/Python nâng cao - K19"
    ]


def test_admin_assigns_class_to_lecturer(client, db, as_user, other_class):
    h = as_user("admin")
    lecturer = user_of(db, "lecturer@codementor.local")
    student = user_of(db, "sv1@codementor.local")
    assert len(client.get("/api/classes", headers=h).json()) == 2
    base = {"name": "Lớp admin tạo", "semester": "HK2"}
    assert client.post("/api/classes", headers=h, json=base).status_code == 422
    assert client.post("/api/classes", headers=h, json={**base, "lecturer_id": str(student.id)}).status_code == 422
    r = client.post("/api/classes", headers=h, json={**base, "lecturer_id": str(lecturer.id)})
    assert r.status_code == 200 and r.json()["lecturer_name"] == "ThS. Trần Thị Huệ"
    moved = client.put(f"/api/classes/{r.json()['id']}", headers=h, json={"lecturer_id": str(other_class.lecturer_id)})
    assert moved.json()["lecturer_name"] == "Giảng viên B"


def test_lecturer_cannot_hand_class_to_someone_else(client, as_user, db, other_class):
    mine = db.scalar(select(ClassRoom).where(ClassRoom.name.like("Lập trình%")))
    r = client.put(
        f"/api/classes/{mine.id}", headers=as_user("lecturer"), json={"lecturer_id": str(other_class.lecturer_id)}
    )
    assert r.status_code == 403


def test_delete_class_with_submissions_needs_force(client, db, as_user, problem):
    h = as_user("lecturer")
    submit(db, "sv1@codementor.local", problem)
    url = f"/api/classes/{problem.class_id}"
    r = client.delete(url, headers=h)
    assert r.status_code == 409 and "1 bài nộp" in r.json()["detail"]
    assert client.get(url, headers=h).status_code == 200
    assert client.delete(url, headers=h, params={"force": True}).status_code == 204
    db.expire_all()
    for model in (ClassRoom, Problem, TestCaseRow, Submission):
        assert db.scalars(select(model)).all() == []


# --- Bài tập & test-case ---
def test_problem_crud_and_defaults(client, db, as_user):
    h = as_user("lecturer")
    class_id = db.scalars(select(ClassRoom)).first().id
    r = client.post(f"/api/classes/{class_id}/problems", headers=h, json={"title": "Fibonacci", "description": "In F(n)"})
    assert r.status_code == 200
    created = r.json()
    assert (created["time_limit_ms"], created["memory_limit_kb"], created["plagiarism_threshold"]) == (1000, 65536, 0.5)
    assert created["public_test_count"] == 0

    r = client.put(f"/api/problems/{created['id']}", headers=h, json={"time_limit_ms": 2000, "plagiarism_threshold": 0.7})
    assert r.json()["time_limit_ms"] == 2000 and r.json()["title"] == "Fibonacci"
    assert len(client.get(f"/api/classes/{class_id}/problems", headers=h).json()) == 4
    assert client.delete(f"/api/problems/{created['id']}", headers=h).status_code == 204
    assert client.get(f"/api/problems/{created['id']}", headers=h).status_code == 404


@pytest.mark.parametrize(
    "bad",
    [
        {"time_limit_ms": 0},
        {"time_limit_ms": -5},
        {"memory_limit_kb": 0},
        {"plagiarism_threshold": 1.2},
        {"plagiarism_threshold": -0.1},
        {"title": "  "},
        {"description": ""},
    ],
)
def test_problem_validation_rejects_and_does_not_save(client, db, as_user, bad):
    h = as_user("lecturer")
    class_id = db.scalars(select(ClassRoom)).first().id
    body = {"title": "A", "description": "B", **bad}
    assert client.post(f"/api/classes/{class_id}/problems", headers=h, json=body).status_code == 422
    problem_id = db.scalars(select(Problem)).first().id
    assert client.put(f"/api/problems/{problem_id}", headers=h, json=bad).status_code == 422
    assert len(client.get(f"/api/classes/{class_id}/problems", headers=h).json()) == 3


def test_test_case_crud_and_hidden_tests_never_leak(client, as_user, problem):
    h = as_user("lecturer")
    url = f"/api/problems/{problem.id}/test-cases"
    r = client.post(url, headers=h, json={"input_data": "2 99\n98 1\n", "expected_output": "BIMAT\n", "is_hidden": True})
    assert r.status_code == 200 and r.json()["is_hidden"] is True
    tc_id = r.json()["id"]
    assert len(client.get(url, headers=h).json()) == 5

    student_views = [
        client.get("/api/problems").text,
        client.get(f"/api/problems/{problem.id}", headers=as_user("sv1")).text,
    ]
    assert all("BIMAT" not in text for text in student_views)
    detail = client.get(f"/api/problems/{problem.id}", headers=as_user("sv1")).json()
    assert detail["hidden_test_count"] == 3 and len(detail["sample_tests"]) == 2
    assert detail["class_name"].startswith("Lập trình")

    r = client.put(f"/api/test-cases/{tc_id}", headers=h, json={"is_hidden": False})
    assert r.json()["is_hidden"] is False and r.json()["expected_output"] == "BIMAT\n"
    assert client.delete(f"/api/test-cases/{tc_id}", headers=h).status_code == 204
    assert client.delete(f"/api/test-cases/{tc_id}", headers=h).status_code == 404


def test_delete_problem_with_submissions_needs_force(client, db, as_user, problem):
    h = as_user("lecturer")
    submit(db, "sv1@codementor.local", problem)
    assert client.delete(f"/api/problems/{problem.id}", headers=h).status_code == 409
    assert client.delete(f"/api/problems/{problem.id}?force=true", headers=h).status_code == 204


# --- Lịch sử nộp bài & mã nguồn ---
def test_students_only_see_their_own_submissions(client, db, as_user, problem):
    mine = submit(db, "sv1@codementor.local", problem, "WA", "# bai sv1", 1)
    theirs = submit(db, "sv2@codementor.local", problem, "AC", "# bai sv2", 2)
    h = as_user("sv1")
    listing = client.get("/api/submissions", headers=h).json()
    assert listing["total"] == 1 and listing["items"][0]["id"] == str(mine.id)
    own = client.get(f"/api/submissions/{mine.id}/source", headers=h)
    assert own.status_code == 200 and own.json()["source_code"] == "# bai sv1"
    assert client.get(f"/api/submissions/{theirs.id}/source", headers=h).status_code == 403
    assert client.get("/api/submissions").status_code == 401


def test_lecturer_sees_only_submissions_of_own_classes(client, db, as_user, problem, other_class):
    foreign_problem = Problem(class_id=other_class.id, title="Bài lớp B", description="x")
    db.add(foreign_problem)
    db.commit()
    inside = submit(db, "sv1@codementor.local", problem, "AC", minutes=1)
    outside = submit(db, "sv2@codementor.local", foreign_problem, "AC", minutes=2)
    h = as_user("lecturer")
    assert [i["id"] for i in client.get("/api/submissions", headers=h).json()["items"]] == [str(inside.id)]
    assert client.get(f"/api/submissions/{inside.id}/source", headers=h).status_code == 200
    assert client.get(f"/api/submissions/{outside.id}/source", headers=h).status_code == 403
    assert client.get("/api/submissions", headers=as_user("admin")).json()["total"] == 2


def test_history_filters_order_and_paging(client, db, as_user, problem):
    for i, st in enumerate(["CE", "WA", "WA", "AC"]):
        submit(db, "sv1@codementor.local", problem, st, minutes=i)
    h = as_user("sv1")
    page = client.get("/api/submissions", headers=h, params={"limit": 2}).json()
    assert page["total"] == 4 and [i["status"] for i in page["items"]] == ["AC", "WA"]
    page2 = client.get("/api/submissions", headers=h, params={"limit": 2, "offset": 2}).json()
    assert [i["status"] for i in page2["items"]] == ["WA", "CE"]
    assert client.get("/api/submissions", headers=h, params={"status": "WA"}).json()["total"] == 2
    assert client.get("/api/submissions", headers=h, params={"limit": 0}).status_code == 422


def test_progress_keeps_solved_even_if_later_attempt_fails(client, db, as_user, problem):
    for i, st in enumerate(["WA", "AC", "TLE"]):
        submit(db, "sv1@codementor.local", problem, st, minutes=i)
    [item] = client.get("/api/me/progress", headers=as_user("sv1")).json()
    assert item["attempts"] == 3 and item["solved"] is True and item["last_status"] == "TLE"
    assert client.get("/api/me/progress", headers=as_user("sv2")).json() == []


# --- Thống kê ---
def test_class_stats_count_students_not_submissions(client, db, as_user, problem):
    submit(db, "sv1@codementor.local", problem, "WA", minutes=1)
    submit(db, "sv1@codementor.local", problem, "AC", minutes=2)
    submit(db, "sv1@codementor.local", problem, "AC", minutes=3)
    submit(db, "sv2@codementor.local", problem, "TLE", minutes=4)
    # Mã mẫu do giảng viên nạp nằm chung bảng submissions nhưng không được tính là bài của sinh viên
    submit(db, "lecturer@codementor.local", problem, "AC", minutes=5)
    stats = client.get(f"/api/classes/{problem.class_id}/stats", headers=as_user("lecturer")).json()
    assert stats["submissions"] == 4 and stats["students_attempted"] == 2
    assert stats["status_counts"] == {"WA": 1, "AC": 2, "TLE": 1}
    row = next(p for p in stats["problems"] if p["problem_id"] == str(problem.id))
    assert row["students_attempted"] == 2 and row["students_solved"] == 1
    assert len(stats["problems"]) == 3
    empty = next(p for p in stats["problems"] if p["problem_id"] != str(problem.id))
    assert empty["submissions"] == 0 and empty["status_counts"] == {}


# --- Quản trị tài khoản ---
def test_admin_creates_user_who_can_log_in(client, as_user):
    h = as_user("admin")
    body = {"full_name": "Nguyễn Văn Tâm", "email": "SV3@CodeMentor.local", "password": "Student@123", "role": "student"}
    r = client.post("/api/admin/users", headers=h, json=body)
    assert r.status_code == 200 and r.json()["email"] == "sv3@codementor.local"
    assert client.post("/api/admin/users", headers=h, json=body).status_code == 409
    login = client.post("/api/auth/login", json={"email": "sv3@codementor.local", "password": "Student@123"})
    assert login.status_code == 200


@pytest.mark.parametrize(
    "bad", [{"email": "khong-phai-email"}, {"password": "ngan"}, {"role": "hieu-truong"}, {"full_name": " "}]
)
def test_create_user_validation(client, as_user, bad):
    body = {"full_name": "A", "email": "a@codementor.local", "password": "12345678", "role": "student", **bad}
    assert client.post("/api/admin/users", headers=as_user("admin"), json=body).status_code == 422


def test_lock_takes_effect_immediately_and_unlock_restores_password(client, db, as_user):
    admin, student = as_user("admin"), as_user("sv1")
    url = f"/api/admin/users/{user_of(db, 'sv1@codementor.local').id}"
    credentials = {"email": "sv1@codementor.local", "password": "Student@123"}
    assert client.put(url, headers=admin, json={"is_locked": True}).json()["is_locked"] is True
    assert client.get("/api/auth/me", headers=student).status_code == 401  # token cũ mất tác dụng ngay
    assert client.post("/api/auth/login", json=credentials).status_code == 401
    # Đặt lại mật khẩu khi đang khóa không được tự mở khóa
    assert client.put(url, headers=admin, json={"password": "MatKhauMoi1"}).json()["is_locked"] is True
    assert client.post("/api/auth/login", json={**credentials, "password": "MatKhauMoi1"}).status_code == 401
    assert client.put(url, headers=admin, json={"is_locked": False}).json()["is_locked"] is False
    assert client.post("/api/auth/login", json={**credentials, "password": "MatKhauMoi1"}).status_code == 200


def test_admin_cannot_lock_or_demote_self(client, db, as_user):
    h = as_user("admin")
    url = f"/api/admin/users/{user_of(db, 'admin@codementor.local').id}"
    assert client.put(url, headers=h, json={"is_locked": True}).status_code == 409
    assert client.put(url, headers=h, json={"role": "student"}).status_code == 409
    assert client.put(url, headers=h, json={"full_name": "Admin mới"}).status_code == 200


def test_lecturer_with_classes_cannot_change_role(client, db, as_user):
    url = f"/api/admin/users/{user_of(db, 'lecturer@codementor.local').id}"
    r = client.put(url, headers=as_user("admin"), json={"role": "student"})
    assert r.status_code == 409 and "1 lớp" in r.json()["detail"]
