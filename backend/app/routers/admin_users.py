"""Quản lý tài khoản và phân quyền RBAC (UC Bảng 2.6, bước 3)."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_roles
from app.models import ClassRoom, User
from app.schemas_web import AdminUserOut, UserCreate, UserUpdate
from app.security import hash_password, is_locked, set_locked

router = APIRouter(prefix="/api/admin/users", tags=["Admin"])
admin_only = require_roles("admin")


def _out(user: User) -> AdminUserOut:
    return AdminUserOut(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        is_locked=is_locked(user.password_hash),
    )


@router.get("", response_model=list[AdminUserOut])
def list_users(_admin: User = Depends(admin_only), db: Session = Depends(get_db)) -> list[AdminUserOut]:
    """[Admin] Danh sách tài khoản kèm vai trò và trạng thái khóa."""
    return [_out(u) for u in db.scalars(select(User).order_by(User.role, User.full_name)).all()]


@router.post("", response_model=AdminUserOut)
def create_user(
    payload: UserCreate, _admin: User = Depends(admin_only), db: Session = Depends(get_db)
) -> AdminUserOut:
    """[Admin] Tạo tài khoản mới với một trong ba vai trò."""
    user = User(
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email này đã có tài khoản."
        ) from exc
    return _out(user)


@router.put("/{id}", response_model=AdminUserOut)
def update_user(
    id: UUID, payload: UserUpdate, admin: User = Depends(admin_only), db: Session = Depends(get_db)
) -> AdminUserOut:
    """[Admin] Đổi họ tên, vai trò, mật khẩu hoặc khóa / mở khóa tài khoản."""
    user = db.get(User, id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Không tìm thấy tài khoản.")

    changes_role = payload.role is not None and payload.role != user.role
    if user.id == admin.id and (changes_role or payload.is_locked):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bạn không thể tự khóa hoặc tự hạ quyền tài khoản đang dùng.",
        )
    if changes_role and user.role == "lecturer":
        owned = db.scalar(
            select(func.count()).select_from(ClassRoom).where(ClassRoom.lecturer_id == user.id)
        )
        if owned:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Giảng viên còn phụ trách {owned} lớp. Hãy giao các lớp này cho người khác trước.",
            )

    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role is not None:
        user.role = payload.role
    if payload.password is not None:
        # Đặt lại mật khẩu không được vô tình mở khóa tài khoản.
        user.password_hash = set_locked(hash_password(payload.password), is_locked(user.password_hash))
    if payload.is_locked is not None:
        user.password_hash = set_locked(user.password_hash, payload.is_locked)
    db.commit()
    return _out(user)
