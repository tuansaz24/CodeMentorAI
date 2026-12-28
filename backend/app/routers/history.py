"""Lịch sử nộp bài và mã nguồn đã nộp (chỉ đọc).

Hai endpoint ghi/chấm bài (POST /api/submissions, GET /api/submissions/{id}) thuộc nhánh dev/tuan. File này chỉ
đọc bảng submissions để phục vụ trang lịch sử của sinh viên và trang đối chiếu của giảng viên.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, contains_eager

from app.database import get_db
from app.deps import get_current_user, get_readable_submission, require_roles
from app.models import ClassRoom, Problem, Submission, User
from app.schemas import SubmissionStatus
from app.schemas_web import (
    ProblemProgressOut,
    SubmissionListItem,
    SubmissionListOut,
    SubmissionSourceOut,
)

router = APIRouter(tags=["Submissions & Sandbox"])


def _item(submission: Submission) -> SubmissionListItem:
    return SubmissionListItem(
        id=submission.id,
        problem_id=submission.problem_id,
        problem_title=submission.problem.title,
        user_id=submission.user_id,
        user_name=submission.user.full_name,
        language=submission.language,
        status=submission.status,
        runtime_ms=submission.runtime_ms,
        memory_kb=submission.memory_kb,
        created_at=submission.created_at,
    )


@router.get("/api/submissions", response_model=SubmissionListOut)
def list_submissions(
    problem_id: UUID | None = None,
    class_id: UUID | None = None,
    sub_status: SubmissionStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SubmissionListOut:
    """[SV: bài của mình / GV: các lớp phụ trách / Admin: tất cả] Lịch sử nộp bài, mới nhất trước."""
    query = (
        select(Submission)
        .join(Submission.user)
        .join(Submission.problem)
        .join(Problem.classroom)
    )
    if user.role == "student":
        query = query.where(Submission.user_id == user.id)
    else:
        # Mã mẫu giảng viên nạp cũng là một dòng submissions, nhưng không phải bài nộp của sinh viên.
        query = query.where(User.role == "student")
        if user.role == "lecturer":
            query = query.where(ClassRoom.lecturer_id == user.id)
    if problem_id is not None:
        query = query.where(Submission.problem_id == problem_id)
    if class_id is not None:
        query = query.where(Problem.class_id == class_id)
    if sub_status is not None:
        query = query.where(Submission.status == sub_status)

    total = db.scalar(select(func.count()).select_from(query.subquery()))
    items = db.scalars(
        query.options(contains_eager(Submission.user), contains_eager(Submission.problem))
        .order_by(Submission.created_at.desc(), Submission.id)
        .limit(limit)
        .offset(offset)
    ).all()
    return SubmissionListOut(total=total or 0, items=[_item(s) for s in items])


@router.get("/api/submissions/{id}/source", response_model=SubmissionSourceOut)
def get_submission_source(
    id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> SubmissionSourceOut:
    """[SV (chủ) / GV phụ trách / Admin] Mã nguồn đã nộp, dùng cho trang chi tiết và đối chiếu đạo văn."""
    submission = get_readable_submission(db, user, id)
    return SubmissionSourceOut(**_item(submission).model_dump(), source_code=submission.source_code)


@router.get("/api/me/progress", response_model=list[ProblemProgressOut])
def my_progress(
    user: User = Depends(require_roles("student")), db: Session = Depends(get_db)
) -> list[ProblemProgressOut]:
    """[Sinh viên] Tiến độ từng bài tập: số lần nộp, đã đúng chưa, kết quả lần nộp gần nhất."""
    rows = db.execute(
        select(Submission.problem_id, Submission.status, Submission.created_at)
        .where(Submission.user_id == user.id)
        .order_by(Submission.created_at)
    ).all()
    progress: dict[UUID, ProblemProgressOut] = {}
    for problem_id, sub_status, created_at in rows:
        previous = progress.get(problem_id)
        progress[problem_id] = ProblemProgressOut(
            problem_id=problem_id,
            attempts=(previous.attempts if previous else 0) + 1,
            solved=(previous.solved if previous else False) or sub_status == "AC",
            last_status=sub_status,
            last_submitted_at=created_at,
        )
    return list(progress.values())
