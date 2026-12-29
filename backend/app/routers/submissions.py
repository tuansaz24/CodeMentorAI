"""Nộp bài và xem kết quả chấm (Hình 2.10). Việc chấm do app/worker.py làm ở tiến trình khác."""
import logging
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from redis.exceptions import RedisError
from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_readable_submission, require_roles
from app.models import Problem, Submission, TestCase, User
from app.schemas import AIFeedbackContract, SubmissionAccepted
from app.schemas_judge import SubmissionCreateIn, SubmissionResultOut
from app.services.judge_queue import JudgeQueue, get_judge_queue
from app.services.similarity import closest_match

router = APIRouter(tags=["Submissions & Sandbox"])
log = logging.getLogger(__name__)


@router.post("/api/submissions", response_model=SubmissionAccepted, status_code=status.HTTP_202_ACCEPTED)
def create_submission(
    payload: SubmissionCreateIn,
    user: User = Depends(require_roles("student")),
    db: Session = Depends(get_db),
    queue: JudgeQueue = Depends(get_judge_queue),
) -> SubmissionAccepted:
    """[Sinh viên] Nộp code, lưu PENDING, đẩy job Redis (LPUSH), trả 202 Accepted."""
    if db.get(Problem, payload.problem_id) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bài tập.")
    if not db.scalar(select(exists().where(TestCase.problem_id == payload.problem_id))):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bài tập này chưa có test-case nên chưa chấm được. Hãy báo giảng viên phụ trách lớp.",
        )
    submission = Submission(user_id=user.id, status="PENDING", **payload.model_dump())
    db.add(submission)
    db.commit()
    try:
        queue.push(submission.id)
    except RedisError as error:
        # Bài đã lưu, khi nào Redis chạy lại thì worker tự tìm ra và chấm.
        log.error("Chưa đẩy được bài %s vào hàng đợi: %s", submission.id, error)
    return SubmissionAccepted(submission_id=submission.id, status="PENDING")


@router.get("/api/submissions/{id}", response_model=SubmissionResultOut)
def get_submission(
    id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SubmissionResultOut:
    """[SV (chủ) / GV phụ trách / Admin] Kết quả chấm từng test, nhận xét AI nếu đã có, và bài giống nhất (chỉ GV, Admin)."""
    submission = get_readable_submission(db, user, id)
    # Sinh viên mà biết điểm này thì có thể sửa rồi nộp lại nhiều lần, tới khi vừa lọt dưới ngưỡng cảnh báo.
    plagiarism = None if user.role == "student" else closest_match(db, submission)
    feedback = submission.ai_feedback
    return SubmissionResultOut(
        submission_id=submission.id,
        status=submission.status,
        runtime_ms=submission.runtime_ms,
        memory_kb=submission.memory_kb,
        plagiarism=plagiarism,
        ai_feedback=AIFeedbackContract.model_validate(feedback, from_attributes=True) if feedback else None,
        compile_output=submission.compile_output,
        test_results=submission.test_results,
    )
