"""Nối Docker Sandbox với PostgreSQL: nạp bài nộp cùng test-case, rồi ghi kết quả chấm."""
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models import Submission, TestCase
from sandbox import Case, CaseResult, JudgeResult

# Test-case có thể rất dài, mà mỗi bài nộp lưu một bản để xem lại.
STORED_CHARS = 4_000


@dataclass(frozen=True)
class Job:
    submission_id: UUID
    language: str
    source_code: str
    time_limit_ms: int
    memory_limit_kb: int
    cases: tuple[Case, ...]
    hidden: tuple[bool, ...]


def load_job(db: Session, submission_id: UUID) -> Job | None:
    """Trả None khi không có gì để chấm: bài đã xóa, đã có kết quả, hoặc bài tập không còn test-case nào."""
    submission = db.get(Submission, submission_id)
    if submission is None or submission.status != "PENDING":
        return None
    # Cùng thứ tự với GET /api/problems/{id}/test-cases, vì giao diện gọi tên test theo số thứ tự.
    tests = db.scalars(
        select(TestCase)
        .where(TestCase.problem_id == submission.problem_id)
        .order_by(TestCase.is_hidden, TestCase.id)
    ).all()
    if not tests:
        return None
    return Job(
        submission_id=submission.id,
        language=submission.language,
        source_code=submission.source_code,
        time_limit_ms=submission.problem.time_limit_ms,
        memory_limit_kb=submission.problem.memory_limit_kb,
        cases=tuple(Case(test.input_data, test.expected_output) for test in tests),
        hidden=tuple(test.is_hidden for test in tests),
    )


def save_result(db: Session, job: Job, result: JudgeResult) -> None:
    submission = db.get(Submission, job.submission_id, with_for_update=True)
    if submission is None or submission.status != "PENDING":
        return  # Bài bị xóa trong lúc chấm, hoặc worker khác đã chấm xong.
    submission.mark_result(
        result.status,
        result.runtime_ms,
        result.memory_kb,
        test_results=_test_results(job, result.cases),
        compile_output=result.compile_output,
    )
    db.commit()


def pending_submissions(db: Session) -> Sequence[UUID]:
    """Bài chưa chấm, cũ trước. Bài tập chưa có test-case thì để đó, khi nào giảng viên thêm test mới chấm."""
    has_tests = exists().where(TestCase.problem_id == Submission.problem_id)
    return db.scalars(
        select(Submission.id)
        .where(Submission.status == "PENDING", has_tests)
        .order_by(Submission.created_at)
    ).all()


def _test_results(job: Job, results: tuple[CaseResult, ...]) -> list[dict[str, Any]] | None:
    if not results:
        return None
    rows = []
    for index, (case, hidden, result) in enumerate(zip(job.cases, job.hidden, results, strict=True), start=1):
        row: dict[str, Any] = {
            "index": index,
            "is_hidden": hidden,
            "status": result.status,
            "runtime_ms": result.runtime_ms,
            "memory_kb": result.memory_kb,
        }
        # Dữ liệu của test ẩn không được lưu cùng bài nộp, nên không endpoint nào lỡ trả ra được.
        if not hidden:
            row["input_data"] = _shorten(case.input_data)
            row["expected_output"] = _shorten(case.expected_output)
            row["actual_output"] = result.output
        rows.append(row)
    return rows


def _shorten(text: str) -> str:
    if len(text) <= STORED_CHARS:
        return text
    return f"{text[:STORED_CHARS]}\n[Đã cắt bớt, tổng cộng {len(text)} ký tự.]"
