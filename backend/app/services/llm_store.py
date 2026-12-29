"""Cấu hình, hạn mức trong ngày và bộ nhớ đệm của trợ giảng AI, đều cất trong Redis (mục 1.3.4 của báo cáo)."""
import json
import logging
from base64 import urlsafe_b64encode
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from hashlib import sha256

from cryptography.fernet import Fernet, InvalidToken
from fastapi import HTTPException, status
from redis import Redis
from redis.exceptions import RedisError

from analysis_engine.feedback import Feedback
from analysis_engine.llm import Gemini, Ollama, Provider
from app.config import settings

CONFIG_KEY = "llm:config"
CACHE_LIFETIME = timedelta(days=30)
VIETNAM = timezone(timedelta(hours=7))  # hạn mức tính theo ngày ở Việt Nam

log = logging.getLogger(__name__)
_redis = Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1, socket_timeout=2)
# Khóa API được mã hóa bằng khóa suy ra từ JWT_SECRET, để ai đọc được Redis cũng không lấy được khóa.
_cipher = Fernet(urlsafe_b64encode(sha256(settings.JWT_SECRET.encode()).digest()))


@dataclass(frozen=True)
class LLMConfig:
    provider: str
    model: str
    daily_limit: int
    api_key: str = field(default="", repr=False)
    updated_at: datetime | None = None

    def main_model(self) -> Provider | None:
        """Mô hình quản trị viên đã chọn. Gemini mà chưa có khóa thì chưa dùng được."""
        if self.provider == "ollama":
            return Ollama(self.model, settings.OLLAMA_BASE_URL)
        return Gemini(self.model, self.api_key) if self.api_key else None

    def models(self) -> list[Provider]:
        """Mô hình chính rồi tới mô hình dự phòng."""
        models = [self.main_model()]
        if self.provider == "gemini":
            # Không có chiều ngược lại: đã chọn Ollama nghĩa là không muốn mã nguồn rời khỏi máy chủ.
            models.append(Ollama(settings.OLLAMA_MODEL, settings.OLLAMA_BASE_URL))
        return [model for model in models if model]


class LLMStore:
    def __init__(self, redis: Redis):
        self.redis = redis

    def config(self) -> LLMConfig:
        """Cấu hình quản trị viên đã lưu; chưa lưu lần nào thì lấy trong tệp .env."""
        saved = json.loads(self.redis.get(CONFIG_KEY) or "{}")
        updated_at = saved.get("updated_at")
        return LLMConfig(
            provider=saved.get("provider", settings.LLM_PROVIDER),
            model=saved.get("model") or _default_model(),
            daily_limit=saved.get("daily_limit", settings.LLM_DAILY_LIMIT),
            api_key=_decrypt(saved["api_key"]) if saved.get("api_key") else _default_key(),
            updated_at=datetime.fromisoformat(updated_at) if updated_at else None,
        )

    def save_config(self, config: LLMConfig) -> LLMConfig:
        saved = {
            "provider": config.provider,
            "model": config.model,
            "daily_limit": config.daily_limit,
            "api_key": _cipher.encrypt(config.api_key.encode()).decode() if config.api_key else "",
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self.redis.set(CONFIG_KEY, json.dumps(saved))
        return self.config()

    def used_today(self) -> int:
        return int(self.redis.get(_today_key()) or 0)

    def take_turn(self, daily_limit: int) -> bool:
        """Dùng một lượt trong ngày. Trả False nếu đã hết lượt."""
        key = _today_key()
        used = self.redis.incr(key)  # INCR cho mỗi yêu cầu một số riêng, nên nhiều người bấm cùng lúc cũng không vượt
        self.redis.expire(key, timedelta(days=2))
        if used > daily_limit:
            self.redis.decr(key)
            return False
        return True

    def cached(self, key: str) -> Feedback | None:
        saved = self.redis.get(f"llm:feedback:{key}")
        return Feedback.model_validate_json(saved) if saved else None

    def remember(self, key: str, feedback: Feedback) -> None:
        self.redis.set(f"llm:feedback:{key}", feedback.model_dump_json(), ex=CACHE_LIFETIME)


def get_store() -> Iterator[LLMStore]:
    """Dependency cho các API trợ giảng AI.

    Mất Redis thì không biết quản trị viên chọn mô hình nào và còn bao nhiêu lượt, nên dừng lại chứ không đoán.
    """
    try:
        yield LLMStore(_redis)
    except RedisError as error:
        log.error("Redis: %s", error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Trợ lý AI tạm dừng vì máy chủ chưa kết nối được Redis. Việc nộp và xem kết quả chấm không bị ảnh hưởng.",
        ) from error


def _default_model() -> str:
    return settings.OLLAMA_MODEL if settings.LLM_PROVIDER == "ollama" else settings.LLM_MODEL


def _default_key() -> str:
    key = settings.GEMINI_API_KEY.strip()
    return "" if key == "your_gemini_api_key_here" else key  # dòng chữ giữ chỗ trong .env.example


def _decrypt(token: str) -> str:
    try:
        return _cipher.decrypt(token).decode()
    except InvalidToken:
        log.warning("JWT_SECRET đã đổi nên không đọc được khóa API đã lưu. Quản trị viên cần nhập lại khóa.")
        return ""


def _today_key() -> str:
    return f"llm:used:{datetime.now(VIETNAM):%Y-%m-%d}"
