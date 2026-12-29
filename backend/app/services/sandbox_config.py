"""Giới hạn của container chấm bài do quản trị viên chỉnh (UC Bảng 2.6), cất trong Redis để mọi worker cùng đọc."""
import json
import logging
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

from fastapi import HTTPException, status
from redis import Redis
from redis.exceptions import RedisError

from app.config import settings
from sandbox import ContainerLimits, Machine

CONFIG_KEY = "sandbox:config"
WORKER_KEY = "sandbox:worker:"

# Worker báo lại mỗi 20 giây. Tắt ngang thì sau một phút không còn được tính nữa.
ANNOUNCE_EVERY_S = 20
FORGET_WORKER_S = 60

log = logging.getLogger(__name__)
_redis = Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1, socket_timeout=2)


@dataclass(frozen=True)
class SandboxSettings:
    limits: ContainerLimits
    updated_at: datetime | None = None


class SandboxConfigStore:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    def load(self) -> SandboxSettings:
        """Cấu hình quản trị viên đã lưu; chưa lưu lần nào thì lấy trong tệp .env."""
        saved = self.redis.get(CONFIG_KEY)
        if not saved:
            return SandboxSettings(_default_limits())
        data = json.loads(saved)
        return SandboxSettings(ContainerLimits(**data["limits"]), datetime.fromisoformat(data["updated_at"]))

    def save(self, limits: ContainerLimits) -> SandboxSettings:
        now = datetime.now(timezone.utc)
        self.redis.set(CONFIG_KEY, json.dumps({"limits": asdict(limits), "updated_at": now.isoformat()}))
        return SandboxSettings(limits, now)

    def announce(self, worker: str, host: str, machine: Machine, concurrency: int) -> None:
        """Worker báo mình đang chạy trên máy nào, để biết cấu hình nào quá sức máy đó."""
        data = {"host": host, "concurrency": concurrency, **asdict(machine)}
        self.redis.set(WORKER_KEY + worker, json.dumps(data), ex=FORGET_WORKER_S)

    def withdraw(self, worker: str) -> None:
        self.redis.delete(WORKER_KEY + worker)

    def beyond_hardware(self, limits: ContainerLimits) -> str | None:
        """Vì sao cấu hình này quá sức một máy chấm đang chạy, hoặc None nếu máy nào cũng đáp ứng được."""
        slots: dict[str, int] = {}
        for worker in self._workers():
            host = worker["host"]
            slots[host] = slots.get(host, 0) + worker["concurrency"]  # một máy có thể chạy nhiều worker
            if limits.cpus > worker["cpus"]:
                return f"Máy chấm {host} chỉ có {worker['cpus']} nhân CPU."
            if limits.memory_mb * slots[host] > worker["memory_mb"]:
                most = worker["memory_mb"] // slots[host]
                return (
                    f"Máy chấm {host} có {worker['memory_mb']} MB bộ nhớ và chấm cùng lúc {slots[host]} bài, "
                    f"nên mỗi bài chỉ được tối đa {most} MB."
                )
        return None

    def _workers(self) -> Iterator[dict]:
        for key in self.redis.scan_iter(WORKER_KEY + "*"):
            if saved := self.redis.get(key):
                yield json.loads(saved)


def _default_limits() -> ContainerLimits:
    return ContainerLimits(
        cpus=settings.SANDBOX_DEFAULT_CPU,
        memory_mb=settings.SANDBOX_DEFAULT_MEMORY_MB,
        timeout_ms=settings.SANDBOX_DEFAULT_TIMEOUT_MS,
        pids_limit=settings.SANDBOX_DEFAULT_PIDS_LIMIT,
    )


def get_sandbox_config() -> Iterator[SandboxConfigStore]:
    """Dependency cho trang quản trị. Mất Redis thì báo rõ, không giả vờ đã lưu."""
    try:
        yield SandboxConfigStore(_redis)
    except RedisError as error:
        log.error("Redis: %s", error)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chưa đọc hoặc lưu được cấu hình máy chấm vì máy chủ chưa kết nối được Redis.",
        ) from error
