"""POST /api/auth/login và GET /api/auth/me (UC Đăng nhập và xác thực RBAC — Bảng 2.1, Hình 2.9)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import User
from app.schemas import LoginRequest, TokenResponse, UserOut
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/api/auth", tags=["Auth (RBAC)"])

# So mật khẩu với một chuỗi băm giả khi email không tồn tại, để thời gian phản hồi của hai trường hợp
# "sai email" và "sai mật khẩu" như nhau; nếu không, đo thời gian là biết email nào có tài khoản.
_DUMMY_HASH = hash_password("codementor-dummy-password")


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """[Công khai] Xác thực email/mật khẩu và cấp phát JWT Token + role."""
    user = db.scalar(select(User).where(User.email == payload.email.strip().lower()))
    password_ok = verify_password(payload.password, user.password_hash if user else _DUMMY_HASH)
    if user is None or not password_ok:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email hoặc mật khẩu không đúng, hoặc tài khoản đã bị khóa.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return TokenResponse(
        access_token=create_access_token(user.id, user.role),
        role=user.role,
        user=UserOut.model_validate(user),
    )


@router.get("/me", response_model=UserOut)
def get_me(user: User = Depends(get_current_user)) -> User:
    """[SV / GV / Admin] Lấy thông tin tài khoản hiện tại từ JWT."""
    return user
