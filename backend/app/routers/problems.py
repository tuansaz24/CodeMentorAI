"""Bài tập và bộ test-case công khai / ẩn (UC Bảng 2.2, Bảng 2.9 – 2.10)."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import get_current_user, get_managed_class, get_managed_problem, require_roles
from app.models import Problem, Submission, TestCase, User
from app.schemas import ProblemSummaryOut, PublicTestCaseOut, TestCaseCreate
from app.schemas_web import (
    ProblemCreateIn,
    ProblemDetailOut,
    ProblemUpdate,
    TestCaseOut,
    TestCaseUpdate,
)

router = APIRouter(tags=["Classes & Problems"])
manager = require_roles("lecturer", "admin")


def problem_summary(problem: Problem) -> ProblemSummaryOut:
    """Chỉ đưa ra nội dung test công khai; test ẩn chỉ lộ số lượng."""
    public_tests = [tc for tc in problem.test_cases if not tc.is_hidden]
    return ProblemSummaryOut(
        id=problem.id,
        class_id=problem.class_id,
        title=problem.title,
        description=problem.description,
        time_limit_ms=problem.time_limit_ms,
        memory_limit_kb=problem.memory_limit_kb,
        plagiarism_threshold=problem.plagiarism_threshold,
        public_test_count=len(public_tests),
        hidden_test_count=len(problem.test_cases) - len(public_tests),
        sample_tests=[PublicTestCaseOut.model_validate(tc) for tc in public_tests],
    )


def _load_problems(db: Session, class_id: UUID | None = None) -> list[ProblemSummaryOut]:
    query = select(Problem).options(selectinload(Problem.test_cases)).order_by(Problem.title)
    if class_id is not None:
        query = query.where(Problem.class_id == class_id)
    return [problem_summary(p) for p in db.scalars(query).all()]


def _get_test_case(db: Session, user: User, test_case_id: UUID) -> TestCase:
    test_case = db.get(TestCase, test_case_id)
    if test_case is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy test-case.")
    get_managed_problem(db, user, test_case.problem_id)
    return test_case


# --- Bài tập ---
@router.get("/api/problems", response_model=list[ProblemSummaryOut], tags=["Problems"])
def list_problems(db: Session = Depends(get_db)) -> list[ProblemSummaryOut]:
    return _load_problems(db)


@router.get("/api/classes/{id}/problems", response_model=list[ProblemSummaryOut])
def list_class_problems(
    id: UUID, user: User = Depends(manager), db: Session = Depends(get_db)
) -> list[ProblemSummaryOut]:
    """[GV phụ trách / Admin] Danh sách bài tập của một lớp."""
    return _load_problems(db, get_managed_class(db, user, id).id)


@router.post("/api/classes/{id}/problems", response_model=ProblemSummaryOut)
def create_problem(
    id: UUID,
    payload: ProblemCreateIn,
    user: User = Depends(manager),
    db: Session = Depends(get_db),
) -> ProblemSummaryOut:
    """[GV / Admin] Tạo bài tập kèm time_limit_ms, memory_limit_kb và plagiarism_threshold."""
    problem = Problem(class_id=get_managed_class(db, user, id).id, **payload.model_dump())
    db.add(problem)
    db.commit()
    return problem_summary(problem)


@router.get("/api/problems/{id}", response_model=ProblemDetailOut)
def get_problem(
    id: UUID, _user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> ProblemDetailOut:
    """[SV / GV / Admin] Đề bài, ràng buộc và các test công khai của một bài tập."""
    problem = db.get(Problem, id)
    if problem is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy bài tập.")
    return ProblemDetailOut(
        **problem_summary(problem).model_dump(),
        class_name=problem.classroom.name,
        semester=problem.classroom.semester,
    )


@router.put("/api/problems/{id}", response_model=ProblemSummaryOut)
def update_problem(
    id: UUID, payload: ProblemUpdate, user: User = Depends(manager), db: Session = Depends(get_db)
) -> ProblemSummaryOut:
    """[GV phụ trách / Admin] Sửa đề bài, giới hạn tài nguyên hoặc ngưỡng cảnh báo đạo văn."""
    problem = get_managed_problem(db, user, id)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(problem, field, value)
    db.commit()
    db.refresh(problem)
    return problem_summary(problem)


@router.delete("/api/problems/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_problem(
    id: UUID,
    force: bool = Query(default=False, description="Xóa cả khi bài tập đã có bài nộp của sinh viên."),
    user: User = Depends(manager),
    db: Session = Depends(get_db),
) -> Response:
    """[GV phụ trách / Admin] Xóa bài tập cùng test-case và bài nộp của nó."""
    problem = get_managed_problem(db, user, id)
    count = db.scalar(
        select(func.count(Submission.id))
        .join(User, Submission.user_id == User.id)
        .where(Submission.problem_id == problem.id, User.role == "student")
    )
    if count and not force:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Bài tập đã có {count} bài nộp của sinh viên. Xóa bài tập sẽ mất toàn bộ các bài này.",
        )
    db.delete(problem)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Test-case ---
@router.get("/api/problems/{id}/test-cases", response_model=list[TestCaseOut])
def list_test_cases(
    id: UUID, user: User = Depends(manager), db: Session = Depends(get_db)
) -> list[TestCase]:
    """[GV phụ trách / Admin] Xem toàn bộ test-case, kể cả test ẩn. Sinh viên không gọi được."""
    problem = get_managed_problem(db, user, id)
    return sorted(problem.test_cases, key=lambda tc: (tc.is_hidden, str(tc.id)))


@router.post("/api/problems/{id}/test-cases", response_model=TestCaseOut)
def add_test_case(
    id: UUID, payload: TestCaseCreate, user: User = Depends(manager), db: Session = Depends(get_db)
) -> TestCase:
    """[GV / Admin] Thêm bộ test-case công khai hoặc ẩn (is_hidden)."""
    problem = get_managed_problem(db, user, id)
    test_case = TestCase(problem_id=problem.id, **payload.model_dump())
    db.add(test_case)
    db.commit()
    return test_case


@router.put("/api/test-cases/{id}", response_model=TestCaseOut)
def update_test_case(
    id: UUID, payload: TestCaseUpdate, user: User = Depends(manager), db: Session = Depends(get_db)
) -> TestCase:
    """[GV phụ trách / Admin] Sửa dữ liệu vào, kết quả mong đợi hoặc cờ ẩn/hiện của một test-case."""
    test_case = _get_test_case(db, user, id)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(test_case, field, value)
    db.commit()
    return test_case


@router.delete("/api/test-cases/{id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_test_case(
    id: UUID, user: User = Depends(manager), db: Session = Depends(get_db)
) -> Response:
    """[GV phụ trách / Admin] Xóa một test-case."""
    db.delete(_get_test_case(db, user, id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
