"""Hàng đợi chấm bài trong Redis (Hình 2.10): API đẩy vào bằng LPUSH, worker lấy ra bằng BRPOP.

Redis chỉ giữ mã bài nộp, còn bài nào chưa chấm thì xem cột submissions.status. Nhờ vậy Redis mất dữ liệu hay
worker tắt ngang cũng không mất bài: worker tìm những bài vẫn còn PENDING rồi đẩy lại.
"""
from collections.abc import Iterable
from uuid import UUID

from redis import Redis

from app.config import settings

QUEUE_KEY = "judge:queue"
SWEEP_KEY = "judge:sweep"

# Phải dài hơn lượt chấm lâu nhất: khởi động 30 giây, biên dịch 30 giây, chạy 45 giây và thời gian chờ container.
CLAIM_S = 180
SWEEP_EVERY_S = 20
REMEMBER_CRASHES_S = 3600


class JudgeQueue:
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    def push(self, submission_id: UUID) -> None:
        self.redis.lpush(QUEUE_KEY, str(submission_id))

    def push_first(self, submission_id: UUID) -> None:
        self.redis.rpush(QUEUE_KEY, str(submission_id))

    def pop(self, wait_s: int) -> UUID | None:
        item = self.redis.brpop([QUEUE_KEY], timeout=wait_s)
        return UUID(item[1]) if item else None

    def claim(self, submission_id: UUID) -> bool:
        """Giữ bài cho một worker. Khóa tự hết hạn, nên worker tắt ngang thì sau đó worker khác chấm lại được."""
        return bool(self.redis.set(_claim_key(submission_id), "1", nx=True, ex=CLAIM_S))

    def release(self, submission_id: UUID) -> None:
        self.redis.delete(_claim_key(submission_id))

    def count_crash(self, submission_id: UUID) -> int:
        """Ghi thêm một lần bài này làm chết container, trả về tổng số lần."""
        key = f"judge:crashes:{submission_id}"
        count = self.redis.incr(key)
        self.redis.expire(key, REMEMBER_CRASHES_S)
        return count

    def start_sweep(self) -> bool:
        """Đến lượt tìm bài bị rơi chưa. Có bao nhiêu worker thì mỗi 20 giây cũng chỉ một worker làm việc này."""
        return bool(self.redis.set(SWEEP_KEY, "1", nx=True, ex=SWEEP_EVERY_S))

    def requeue_lost(self, pending: Iterable[UUID]) -> int:
        """Đẩy lại những bài PENDING không nằm trong hàng đợi và cũng không có worker nào đang chấm."""
        queued = set(self.redis.lrange(QUEUE_KEY, 0, -1))
        lost = [str(id) for id in pending if str(id) not in queued and not self.redis.exists(_claim_key(id))]
        if lost:
            self.redis.lpush(QUEUE_KEY, *lost)
        return len(lost)


def _claim_key(submission_id: UUID) -> str:
    return f"judge:running:{submission_id}"


_redis = Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1, socket_timeout=2)


def get_judge_queue() -> JudgeQueue:
    return JudgeQueue(_redis)
