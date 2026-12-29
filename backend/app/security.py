"""Băm mật khẩu và cấp phát / giải mã JWT Token (§1.1.3 báo cáo, Bảng 2.14)."""
from datetime import datetime, timedelta, timezone
from uuid import UUID

import bcrypt
import jwt

from app.config import settings

# Tài khoản bị khóa được đánh dấu bằng "!" trước chuỗi băm (cách `usermod -L` của Linux làm),
# nhờ vậy khóa/mở khóa được mà không phải thêm cột vào bảng users đã chốt ở Bảng 2.7.
LOCK_PREFIX = "!"


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        # Chuỗi băm bị khóa ("!...") hoặc hỏng: coi như sai mật khẩu, không để lộ lý do.
        return False


def is_locked(password_hash: str) -> bool:
    return password_hash.startswith(LOCK_PREFIX)


def set_locked(password_hash: str, locked: bool) -> str:
    bare = password_hash.removeprefix(LOCK_PREFIX)
    return f"{LOCK_PREFIX}{bare}" if locked else bare


def create_access_token(user_id: UUID, role: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> UUID | None:
    """Trả về id người dùng, hoặc None nếu token sai chữ ký, hết hạn hay sai định dạng."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        return UUID(payload["sub"])
    except (jwt.InvalidTokenError, ValueError):
        return None
