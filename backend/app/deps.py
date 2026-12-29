"""Dependency dùng chung cho cả ba nhánh: xác thực JWT, kiểm tra vai trò (RBAC), kiểm tra chủ sở hữu.

Cách dùng trong một endpoint:

    @router.get("/api/...")
    def handler(user: User = Depends(require_roles("lecturer", "admin")), db: Session = Depends(get_db)):
        problem = get_managed_problem(db, user, problem_id)
"""
from collections.abc import Callable
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ClassRoom, Problem, Submission, User
from app.security import decode_access_token, is_locked

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Phiên đăng nhập không hợp lệ hoặc đã hết hạn. Hãy đăng nhập lại.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise unauthorized
    # Luôn đọc lại từ CSDL: đổi vai trò hoặc khóa tài khoản có hiệu lực ngay, không chờ token hết hạn.
    user = db.get(User, user_id)
    if user is None or is_locked(user.password_hash):
        raise unauthorized
    return user


def require_roles(*roles: str) -> Callable[..., User]:
    def _check(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Tài khoản của bạn không có quyền dùng chức năng này.",
            )
        return user

    return _check


def _not_found(what: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Không tìm thấy {what}.")


def can_manage_class(user: User, classroom: ClassRoom) -> bool:
    return user.role == "admin" or (user.role == "lecturer" and classroom.lecturer_id == user.id)


def _ensure_manager(user: User, classroom: ClassRoom) -> None:
    if not can_manage_class(user, classroom):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Lớp này do giảng viên khác phụ trách.",
        )


def get_managed_class(db: Session, user: User, class_id: UUID) -> ClassRoom:
    classroom = db.get(ClassRoom, class_id)
    if classroom is None:
        raise _not_found("lớp học")
    _ensure_manager(user, classroom)
    return classroom


def get_managed_problem(db: Session, user: User, problem_id: UUID) -> Problem:
    problem = db.get(Problem, problem_id)
    if problem is None:
        raise _not_found("bài tập")
    _ensure_manager(user, problem.classroom)
    return problem


def get_readable_submission(db: Session, user: User, submission_id: UUID) -> Submission:
    """Bài nộp chỉ mở cho chính sinh viên đã nộp, giảng viên phụ trách lớp và quản trị viên."""
    submission = db.get(Submission, submission_id)
    if submission is None:
        raise _not_found("bài nộp")
    if submission.user_id != user.id and not can_manage_class(user, submission.problem.classroom):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Bạn chỉ xem được bài nộp của chính mình.",
        )
    return submission
