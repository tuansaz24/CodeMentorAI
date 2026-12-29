"""Trợ giảng AI theo phương pháp Socratic (UC Bảng 2.5, Hình 2.12 của báo cáo)."""
from threading import BoundedSemaphore
from typing import Any
from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from analysis_engine.feedback import Feedback
from analysis_engine.llm import LLMUnavailable, ask_for_feedback
from analysis_engine.prompt import FailedTest, ReviewContext, build_prompt, cache_key
from analysis_engine.structure import summarize
from app.models import AIFeedback, Submission
from app.schemas import AIFeedbackContract
from app.services.llm_store import LLMStore

# Chờ mô hình trả lời mất nhiều giây và chiếm trọn một luồng của máy chủ. Chừa luồng lại cho đăng nhập, nộp bài.
_model_calls = BoundedSemaphore(10)


class OutOfTurns(Exception):
    """Đã dùng hết hạn mức gọi mô hình trong ngày."""


class LLMMentorService:
    def __init__(self, db: Session, store: LLMStore):
        self.db = db
        self.store = store

    def review_submission(self, submission: Submission) -> AIFeedbackContract:
        """Nhận xét đã lưu của bài này, hoặc của bài cùng cấu trúc, hoặc hỏi mô hình rồi lưu lại."""
        if submission.ai_feedback:
            return AIFeedbackContract.model_validate(submission.ai_feedback, from_attributes=True)
        submission_id, context = submission.id, _context(submission)
        key = cache_key(context)
        feedback = self.store.cached(key)
        if feedback is None:
            feedback = self._ask_model(context)
            self.store.remember(key, feedback)
        self._save(submission_id, feedback)
        return AIFeedbackContract(**feedback.model_dump())

    def _ask_model(self, context: ReviewContext) -> Feedback:
        if not _model_calls.acquire(blocking=False):
            raise LLMUnavailable("Đang có quá nhiều bài chờ nhận xét cùng lúc.")
        try:
            config = self.store.config()
            if not self.store.take_turn(config.daily_limit):
                raise OutOfTurns
            self.db.commit()  # trả kết nối CSDL cho các yêu cầu khác dùng trong lúc chờ mô hình
            return ask_for_feedback(build_prompt(context), config.models()).without_solution()
        finally:
            _model_calls.release()

    def _save(self, submission_id: UUID, feedback: Feedback) -> None:
        self.db.add(AIFeedback(submission_id=submission_id, **feedback.model_dump()))
        try:
            self.db.commit()
        except IntegrityError:
            # Mở bài ở hai thẻ cùng lúc thì thẻ kia đã lưu trước, hoặc bài nộp vừa bị xóa.
            self.db.rollback()


def _context(submission: Submission) -> ReviewContext:
    problem = submission.problem
    results = submission.test_results or []
    return ReviewContext(
        title=problem.title,
        description=problem.description,
        time_limit_ms=problem.time_limit_ms,
        memory_limit_kb=problem.memory_limit_kb,
        language=submission.language,
        source_code=submission.source_code,
        status=submission.status,
        runtime_ms=submission.runtime_ms,
        memory_kb=submission.memory_kb,
        structure=summarize(submission.source_code, submission.language),
        samples=tuple(
            sorted((test.input_data, test.expected_output) for test in problem.test_cases if not test.is_hidden)
        ),
        passed=(sum(row["status"] == "AC" for row in results), len(results)) if results else None,
        failed_test=_first_failed(results),
        compile_output=submission.compile_output,
    )


def _first_failed(results: list[dict[str, Any]]) -> FailedTest | None:
    for row in results:
        if row["status"] != "AC" and not row["is_hidden"]:
            printed = row["actual_output"] if row["status"] == "WA" else None
            return FailedTest(row["input_data"], row["expected_output"], printed)
    return None
