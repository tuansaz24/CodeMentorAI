"""Schema bổ sung cho phần Web Full-stack (nhánh dev/long).

Các schema đã chốt trong hợp đồng (Bảng 2.14) vẫn nằm ở app/schemas.py và không bị sửa. File này chỉ
kế thừa chúng rồi thêm trường, nên Frontend cũ đọc theo hợp đồng gốc vẫn chạy đúng.
"""
from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schemas import (
    ClassCreate,
    ClassOut,
    LanguageType,
    ProblemCreate,
    ProblemSummaryOut,
    RoleType,
    SubmissionStatus,
    UserOut,
)

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Semester = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Description = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=150,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]
# bcrypt chỉ dùng 72 byte đầu, nên chặn mật khẩu dài hơn thay vì âm thầm cắt bớt.
Password = Annotated[str, StringConstraints(min_length=8, max_length=72)]


# --- Lớp học ---
class ClassCreateIn(ClassCreate):
    name: Name
    semester: Semester
    lecturer_id: UUID | None = Field(
        default=None,
        description="Chỉ quản trị viên dùng để giao lớp cho một giảng viên; giảng viên tự tạo lớp thì bỏ trống.",
    )


class ClassUpdate(BaseModel):
    name: Name | None = None
    semester: Semester | None = None
    lecturer_id: UUID | None = None


class ClassSummaryOut(ClassOut):
    lecturer_name: str
    problem_count: int
    submission_count: int


# --- Bài tập ---
class ProblemCreateIn(ProblemCreate):
    title: Title
    description: Description


class ProblemUpdate(BaseModel):
    title: Title | None = None
    description: Description | None = None
    time_limit_ms: int | None = Field(default=None, gt=0)
    memory_limit_kb: int | None = Field(default=None, gt=0)
    plagiarism_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class ProblemDetailOut(ProblemSummaryOut):
    class_name: str
    semester: str


# --- Test-case ---
class TestCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    problem_id: UUID
    input_data: str
    expected_output: str
    is_hidden: bool


class TestCaseUpdate(BaseModel):
    input_data: str | None = None
    expected_output: str | None = None
    is_hidden: bool | None = None


# --- Thống kê lớp ---
class ProblemStatsOut(BaseModel):
    problem_id: UUID
    title: str
    submissions: int
    status_counts: dict[SubmissionStatus, int]
    students_attempted: int
    students_solved: int


class ClassStatsOut(BaseModel):
    class_id: UUID
    submissions: int
    students_attempted: int
    status_counts: dict[SubmissionStatus, int]
    problems: list[ProblemStatsOut]


# --- Lịch sử nộp bài ---
class SubmissionListItem(BaseModel):
    id: UUID
    problem_id: UUID
    problem_title: str
    user_id: UUID
    user_name: str
    language: LanguageType
    status: SubmissionStatus
    runtime_ms: int | None
    memory_kb: int | None
    created_at: datetime


class SubmissionListOut(BaseModel):
    total: int
    items: list[SubmissionListItem]


class SubmissionSourceOut(SubmissionListItem):
    source_code: str


class ProblemProgressOut(BaseModel):
    problem_id: UUID
    attempts: int
    solved: bool
    last_status: SubmissionStatus
    last_submitted_at: datetime


# --- Quản trị tài khoản ---
class AdminUserOut(UserOut):
    is_locked: bool


class UserCreate(BaseModel):
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
    email: Email
    password: Password
    role: RoleType


class UserUpdate(BaseModel):
    full_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ] | None = None
    role: RoleType | None = None
    is_locked: bool | None = None
    password: Password | None = None
