"""ORM models đồng bộ với Báo cáo KLTN CodeMentor AI (Chương 2: Bảng 2.7 – 2.13, Hình 2.14).

Quy ước kiểu dữ liệu:
- Khóa chính (PK) & khóa ngoại (FK): UUID trên cả 7 bảng (PostgreSQL UUID, fallback CHAR(32) trên SQLite).
- Các cột role / status / tier: PostgreSQL native ENUM (CHECK constraint khi chạy SQLite).
- ast_fingerprints.hash_values_json & ai_feedback.logic_flaws: PostgreSQL JSONB (JSON trên SQLite).
"""
from datetime import datetime
from typing import Any
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# Dùng JSONB trên PostgreSQL 16 và JSON khi chạy kiểm thử cục bộ trên SQLite
JSON_TYPE = JSON().with_variant(postgresql.JSONB(), "postgresql")
# Cột JSON được bỏ trống: None thành NULL của SQL chứ không phải chữ null của JSON
NULLABLE_JSON_TYPE = JSON(none_as_null=True).with_variant(postgresql.JSONB(none_as_null=True), "postgresql")

user_role_enum = Enum("admin", "lecturer", "student", name="user_role")
submission_status_enum = Enum(
    "PENDING", "AC", "WA", "TLE", "MLE", "CE", "RE", name="submission_status"
)
ast_tier_enum = Enum("same_class", "historical", "seed", name="ast_tier")


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(user_role_enum, nullable=False)

    classes_taught: Mapped[list["ClassRoom"]] = relationship(back_populates="lecturer")
    submissions: Mapped[list["Submission"]] = relationship(back_populates="user")


class ClassRoom(Base):
    __tablename__ = "classes"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    lecturer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    semester: Mapped[str] = mapped_column(String(50), nullable=False)

    lecturer: Mapped["User"] = relationship(back_populates="classes_taught")
    problems: Mapped[list["Problem"]] = relationship(
        back_populates="classroom", cascade="all, delete-orphan"
    )


class Problem(Base):
    __tablename__ = "problems"
    __table_args__ = (
        CheckConstraint("time_limit_ms > 0", name="ck_problems_time_limit_positive"),
        CheckConstraint("memory_limit_kb > 0", name="ck_problems_memory_limit_positive"),
        CheckConstraint(
            "plagiarism_threshold >= 0.0 AND plagiarism_threshold <= 1.0",
            name="ck_problems_plagiarism_threshold_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("classes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    time_limit_ms: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1000")
    memory_limit_kb: Mapped[int] = mapped_column(Integer, nullable=False, server_default="65536")
    plagiarism_threshold: Mapped[float] = mapped_column(Float, nullable=False, server_default="0.5")

    classroom: Mapped["ClassRoom"] = relationship(back_populates="problems")
    test_cases: Mapped[list["TestCase"]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )
    submissions: Mapped[list["Submission"]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )
    ast_fingerprints: Mapped[list["ASTFingerprint"]] = relationship(
        back_populates="problem", cascade="all, delete-orphan"
    )


class TestCase(Base):
    __tablename__ = "test_cases"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    input_data: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    is_hidden: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    problem: Mapped["Problem"] = relationship(back_populates="test_cases")


class Submission(Base):
    __tablename__ = "submissions"
    __table_args__ = (
        CheckConstraint(
            "language IN ('c', 'cpp', 'java', 'python')",
            name="ck_submissions_language",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("problems.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    language: Mapped[str] = mapped_column(String(20), nullable=False)
    source_code: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(submission_status_enum, nullable=False, default="PENDING")
    runtime_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    memory_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    # Chi tiết chỉ cần khi mở một bài nộp, nên các trang danh sách không phải tải theo.
    test_results: Mapped[list[dict[str, Any]] | None] = mapped_column(
        NULLABLE_JSON_TYPE, nullable=True, deferred=True, deferred_group="details"
    )
    compile_output: Mapped[str | None] = mapped_column(
        Text, nullable=True, deferred=True, deferred_group="details"
    )

    problem: Mapped["Problem"] = relationship(back_populates="submissions")
    user: Mapped["User"] = relationship(back_populates="submissions")
    ast_fingerprints: Mapped[list["ASTFingerprint"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )
    ai_feedback: Mapped["AIFeedback | None"] = relationship(
        back_populates="submission", cascade="all, delete-orphan", uselist=False
    )

    def mark_result(
        self,
        status: str,
        runtime_ms: int | None,
        memory_kb: int | None,
        test_results: list[dict[str, Any]] | None = None,
        compile_output: str | None = None,
    ) -> None:
        self.status = status
        self.runtime_ms = runtime_ms
        self.memory_kb = memory_kb
        self.test_results = test_results
        self.compile_output = compile_output


class ASTFingerprint(Base):
    __tablename__ = "ast_fingerprints"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("submissions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    problem_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("problems.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    tier: Mapped[str] = mapped_column(ast_tier_enum, nullable=False)
    hash_values_json: Mapped[Any] = mapped_column(JSON_TYPE, nullable=False)

    submission: Mapped["Submission"] = relationship(back_populates="ast_fingerprints")
    problem: Mapped["Problem"] = relationship(back_populates="ast_fingerprints")


class AIFeedback(Base):
    __tablename__ = "ai_feedback"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    submission_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("submissions.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    time_complexity: Mapped[str] = mapped_column(String(50), nullable=False)
    space_complexity: Mapped[str] = mapped_column(String(50), nullable=False)
    logic_flaws: Mapped[list[str]] = mapped_column(JSON_TYPE, nullable=False)
    optimization_hint: Mapped[str] = mapped_column(Text, nullable=False)

    submission: Mapped["Submission"] = relationship(back_populates="ai_feedback")
