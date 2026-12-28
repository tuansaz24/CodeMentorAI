"""Seed dữ liệu mẫu Giai đoạn 1 (idempotent — chạy lại nhiều lần không trùng dữ liệu).

Đồng bộ với Báo cáo KLTN CodeMentor AI (Phần 1 §3.3 & Chương 2 Bảng 2.7 – 2.13):
- Khóa chính & khóa ngoại dùng UUID tất định (uuid5) để cả 3 máy có ID giống hệt nhau.
- 1 tài khoản admin, 1 giảng viên (ThS. Trần Thị Huệ), 2 sinh viên.
- 1 lớp học mẫu (HK1_2026_2027) và 3 bài tập mẫu (mỗi bài 2 test công khai + 2 test ẩn).
"""
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import ClassRoom, Problem, TestCase, User
from app.security import hash_password

SEED_NAMESPACE = uuid.UUID("7f3b5c10-2026-4a00-9c00-000000000001")


def _seed_id(key: str) -> uuid.UUID:
    return uuid.uuid5(SEED_NAMESPACE, key)


SEED_USERS = [
    {
        "full_name": "Quản trị viên Hệ thống",
        "email": "admin@codementor.local",
        "password": "Admin@123",
        "role": "admin",
    },
    {
        "full_name": "ThS. Trần Thị Huệ",
        "email": "lecturer@codementor.local",
        "password": "Lecturer@123",
        "role": "lecturer",
    },
    {
        "full_name": "Vũ Xuân Tuấn",
        "email": "sv1@codementor.local",
        "password": "Student@123",
        "role": "student",
    },
    {
        "full_name": "Trần Đức Long",
        "email": "sv2@codementor.local",
        "password": "Student@123",
        "role": "student",
    },
]

SEED_CLASS = {
    "name": "Lập trình C++/Python nâng cao - K19",
    "semester": "HK1_2026_2027",
}

SEED_PROBLEMS = [
    {
        "key": "a-plus-b",
        "title": "Tính tổng hai số nguyên (A + B)",
        "description": (
            "Cho hai số nguyên A và B (-10^9 <= A, B <= 10^9). "
            "Hãy in ra tổng A + B trên một dòng duy nhất."
        ),
        "time_limit_ms": 1000,
        "memory_limit_kb": 65536,
        "plagiarism_threshold": 0.85,
        "test_cases": [
            {"input_data": "3 5\n", "expected_output": "8\n", "is_hidden": False},
            {"input_data": "-10 4\n", "expected_output": "-6\n", "is_hidden": False},
            {"input_data": "1000000000 1000000000\n", "expected_output": "2000000000\n", "is_hidden": True},
            {"input_data": "0 0\n", "expected_output": "0\n", "is_hidden": True},
        ],
    },
    {
        "key": "two-sum",
        "title": "Two Sum — Tìm cặp chỉ số có tổng bằng K",
        "description": (
            "Dòng 1 gồm số nguyên dương n (2 <= n <= 10^5) và số nguyên target. "
            "Dòng 2 gồm n số nguyên a[0..n-1]. "
            "In ra hai chỉ số i j (0 <= i < j < n) sao cho a[i] + a[j] == target."
        ),
        "time_limit_ms": 1500,
        "memory_limit_kb": 131072,
        "plagiarism_threshold": 0.75,
        "test_cases": [
            {"input_data": "4 9\n2 7 11 15\n", "expected_output": "0 1\n", "is_hidden": False},
            {"input_data": "3 6\n3 2 4\n", "expected_output": "1 2\n", "is_hidden": False},
            {"input_data": "5 0\n-3 4 3 90 1\n", "expected_output": "0 2\n", "is_hidden": True},
            {"input_data": "2 6\n3 3\n", "expected_output": "0 1\n", "is_hidden": True},
        ],
    },
    {
        "key": "prime-check",
        "title": "Kiểm tra số nguyên tố",
        "description": (
            "Cho số nguyên không âm n (0 <= n <= 10^12). "
            "In ra YES nếu n là số nguyên tố, ngược lại in ra NO."
        ),
        "time_limit_ms": 1000,
        "memory_limit_kb": 65536,
        "plagiarism_threshold": 0.80,
        "test_cases": [
            {"input_data": "7\n", "expected_output": "YES\n", "is_hidden": False},
            {"input_data": "10\n", "expected_output": "NO\n", "is_hidden": False},
            {"input_data": "1\n", "expected_output": "NO\n", "is_hidden": True},
            {"input_data": "999999937\n", "expected_output": "YES\n", "is_hidden": True},
        ],
    },
]


def seed_database(db: Session) -> dict[str, int]:
    """Chèn dữ liệu mẫu nếu chưa tồn tại và trả về thống kê bản ghi."""
    users_by_email: dict[str, User] = {}
    for item in SEED_USERS:
        user = db.scalar(select(User).where(User.email == item["email"]))
        if user is None:
            user = User(
                id=_seed_id(f"user:{item['email']}"),
                full_name=item["full_name"],
                email=item["email"],
                password_hash=hash_password(item["password"]),
                role=item["role"],
            )
            db.add(user)
            db.flush()
        users_by_email[item["email"]] = user

    lecturer = users_by_email["lecturer@codementor.local"]
    classroom = db.scalar(
        select(ClassRoom).where(
            ClassRoom.name == SEED_CLASS["name"],
            ClassRoom.semester == SEED_CLASS["semester"],
        )
    )
    if classroom is None:
        classroom = ClassRoom(
            id=_seed_id(f"class:{SEED_CLASS['semester']}:{SEED_CLASS['name']}"),
            name=SEED_CLASS["name"],
            lecturer_id=lecturer.id,
            semester=SEED_CLASS["semester"],
        )
        db.add(classroom)
        db.flush()

    problem_count = 0
    test_case_count = 0
    for p_data in SEED_PROBLEMS:
        problem = db.scalar(
            select(Problem).where(
                Problem.class_id == classroom.id,
                Problem.title == p_data["title"],
            )
        )
        if problem is None:
            problem = Problem(
                id=_seed_id(f"problem:{p_data['key']}"),
                class_id=classroom.id,
                title=p_data["title"],
                description=p_data["description"],
                time_limit_ms=p_data["time_limit_ms"],
                memory_limit_kb=p_data["memory_limit_kb"],
                plagiarism_threshold=p_data["plagiarism_threshold"],
            )
            db.add(problem)
            db.flush()
            for idx, tc in enumerate(p_data["test_cases"], start=1):
                db.add(
                    TestCase(
                        id=_seed_id(f"testcase:{p_data['key']}:{idx}"),
                        problem_id=problem.id,
                        input_data=tc["input_data"],
                        expected_output=tc["expected_output"],
                        is_hidden=tc["is_hidden"],
                    )
                )
                test_case_count += 1
        else:
            test_case_count += len(problem.test_cases)
        problem_count += 1

    db.commit()
    return {
        "users": len(users_by_email),
        "classes": 1,
        "problems": problem_count,
        "test_cases": test_case_count,
    }


def main() -> None:
    with SessionLocal() as db:
        summary = seed_database(db)
        print(f"Seed hoàn tất: {summary}")


if __name__ == "__main__":
    main()
