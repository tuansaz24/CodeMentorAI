"""Lớp học theo học kỳ: xem, tạo, sửa, xóa và thống kê (UC Bảng 2.2)."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import get_managed_class, require_roles
from app.models import ClassRoom, Problem, Submission, User
from app.schemas_web import (
    ClassCreateIn,
    ClassStatsOut,
    ClassSummaryOut,
    ClassUpdate,
    ProblemStatsOut,
)

router = APIRouter(prefix="/api/classes", tags=["Classes & Problems"])
manager = require_roles("lecturer", "admin")


def _student_submissions():
    """Bài nộp của sinh viên. Bỏ mã mẫu do giảng viên nạp vì chúng cũng nằm trong bảng submissions."""
    return (
        select(Submission)
        .join(User, Submission.user_id == User.id)
        .where(User.role == "student")
    )


def _summaries(db: Session, classes: list[ClassRoom]) -> list[ClassSummaryOut]:
    ids = [c.id for c in classes]
    problems = dict(
        db.execute(
            select(Problem.class_id, func.count()).where(Problem.class_id.in_(ids)).group_by(Problem.class_id)
        ).all()
    )
    submissions = dict(
        db.execute(
            select(Problem.class_id, func.count(Submission.id))
            .join(Submission, Submission.problem_id == Problem.id)
            .join(User, Submission.user_id == User.id)
            .where(Problem.class_id.in_(ids), User.role == "student")
            .group_by(Problem.class_id)
        ).all()
    )
    return [
        ClassSummaryOut(
            id=c.id,
            name=c.name,
            lecturer_id=c.lecturer_id,
            semester=c.semester,
            lecturer_name=c.lecturer.full_name,
            problem_count=problems.get(c.id, 0),
            submission_count=submissions.get(c.id, 0),
        )
        for c in classes
    ]


def _resolve_lecturer(db: Session, user: User, lecturer_id: UUID | None) -> UUID:
    """Giảng viên chỉ đứng tên lớp của mình; quản trị viên phải chỉ rõ giao lớp cho ai."""
    if user.role == "lecturer":
        if lecturer_id not in (None, user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Chỉ quản trị viên mới giao lớp cho giảng viên khác được.",
            )
        return user.id
    lecturer = db.get(User, lecturer_id) if lecturer_id else None
    if lecturer is None or lecturer.role != "lecturer":
        raise HTTPException(
            status_code=422,
            detail="Hãy chọn giảng viên phụ trách lớp.",
        )
    return lecturer.id


@router.get("", response_model=list[ClassSummaryOut])
def list_classes(
    user: User = Depends(manager), db: Session = Depends(get_db)
) -> list[ClassSummaryOut]:
    """[GV / Admin] Xem danh sách lớp học theo học kỳ. Giảng viên chỉ thấy lớp mình phụ trách."""
    query = select(ClassRoom).options(joinedload(ClassRoom.lecturer))
    if user.role == "lecturer":
        query = query.where(ClassRoom.lecturer_id == user.id)
    classes = db.scalars(query.order_by(ClassRoom.semester.desc(), ClassRoom.name)).all()
    return _summaries(db, list(classes))


@router.post("", response_model=ClassSummaryOut)
def create_class(
    payload: ClassCreateIn, user: User = Depends(manager), db: Session = Depends(get_db)
) -> ClassSummaryOut:
    """[GV / Admin] Tạo mới lớp học theo học kỳ."""
    classroom = ClassRoom(
        name=payload.name,
        semester=payload.semester,
        lecturer_id=_resolve_lecturer(db, user, payload.lecturer_id),
    )
    db.add(classroom)
    db.commit()
    return _summaries(db, [classroom])[0]


@router.get("/{id}", response_model=ClassSummaryOut)
def get_class(
    id: UUID, user: User = Depends(manager), db: Session = Depends(get_db)
) -> ClassSummaryOut:
    """[GV phụ trách / Admin] Xem một lớp học."""
    return _summaries(db, [get_managed_class(db, user, id)])[0]


@router.put("/{id}", response_model=ClassSummaryOut)
def update_class(
    id: UUID, payload: ClassUpdate, user: User = Depends(manager), db: Session = Depends(get_db)
) -> ClassSummaryOut:
    """[GV phụ trách / Admin] Sửa tên lớp, học kỳ; quản trị viên đổi được giảng viên phụ trách."""
    classroom = get_managed_class(db, user, id)
    if payload.name is not None:
        classroom.name = payload.name
    if payload.semester is not None:
        classroom.semester = payload.semester
    if payload.lecturer_id is not None:
        classroom.lecturer_id = _resolve_lecturer(db, user, payload.lecturer_id)
    db.commit()
    db.refresh(classroom)
    return _summaries(db, [classroom])[0]


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_class(
    id: UUID,
    force: bool = Query(default=False, description="Xóa cả khi lớp đã có bài nộp của sinh viên."),
    user: User = Depends(manager),
    db: Session = Depends(get_db),
) -> Response:
    """[GV phụ trách / Admin] Xóa lớp cùng toàn bộ bài tập, test-case và bài nộp bên trong."""
    classroom = get_managed_class(db, user, id)
    count = _summaries(db, [classroom])[0].submission_count
    if count and not force:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Lớp đã có {count} bài nộp của sinh viên. Xóa lớp sẽ mất toàn bộ các bài này.",
        )
    db.delete(classroom)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{id}/stats", response_model=ClassStatsOut)
def class_stats(
    id: UUID, user: User = Depends(manager), db: Session = Depends(get_db)
) -> ClassStatsOut:
    """[GV phụ trách / Admin] Thống kê kết quả cả lớp theo từng bài tập và từng trạng thái chấm."""
    classroom = get_managed_class(db, user, id)
    problems = db.scalars(
        select(Problem).where(Problem.class_id == classroom.id).order_by(Problem.title)
    ).all()
    rows = db.execute(
        _student_submissions()
        .join(Problem, Submission.problem_id == Problem.id)
        .where(Problem.class_id == classroom.id)
        .with_only_columns(Submission.problem_id, Submission.user_id, Submission.status, func.count())
        .group_by(Submission.problem_id, Submission.user_id, Submission.status)
    ).all()

    per_problem: dict[UUID, dict[str, int]] = {p.id: {} for p in problems}
    attempted: dict[UUID, set[UUID]] = {p.id: set() for p in problems}
    solved: dict[UUID, set[UUID]] = {p.id: set() for p in problems}
    total: dict[str, int] = {}
    for problem_id, user_id, sub_status, count in rows:
        per_problem[problem_id][sub_status] = per_problem[problem_id].get(sub_status, 0) + count
        total[sub_status] = total.get(sub_status, 0) + count
        attempted[problem_id].add(user_id)
        if sub_status == "AC":
            solved[problem_id].add(user_id)

    return ClassStatsOut(
        class_id=classroom.id,
        submissions=sum(total.values()),
        students_attempted=len(set().union(*attempted.values())),
        status_counts=total,
        problems=[
            ProblemStatsOut(
                problem_id=p.id,
                title=p.title,
                submissions=sum(per_problem[p.id].values()),
                status_counts=per_problem[p.id],
                students_attempted=len(attempted[p.id]),
                students_solved=len(solved[p.id]),
            )
            for p in problems
        ],
    )
