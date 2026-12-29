"""Judge Worker: lấy bài từ hàng đợi Redis, chấm trong Docker Sandbox, ghi kết quả rồi tính dấu vân tay AST.

Đứng ở thư mục backend/, máy đã bật Docker và dựng ba image chấm bài:

    python -m app.worker                    số bài chấm cùng lúc lấy từ JUDGE_CONCURRENCY trong .env
    python -m app.worker --concurrency 4

Muốn chấm được nhiều bài hơn thì tăng --concurrency hoặc mở thêm worker, kể cả trên máy khác cùng nối tới Redis
và PostgreSQL này.
"""
import argparse
import logging
import os
import socket
import sys
import threading
import time
from contextlib import suppress
from dataclasses import replace
from uuid import UUID

from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.database import SessionLocal
from app.services.judge_queue import JudgeQueue
from app.services.judging import Job, load_job, pending_submissions, save_result
from app.services.sandbox_config import ANNOUNCE_EVERY_S, SandboxConfigStore
from app.services.similarity import save_fingerprint
from sandbox import (
    ALL_IMAGES,
    CaseResult,
    ContainerCrashed,
    ContainerLimits,
    JudgeResult,
    Machine,
    SandboxError,
    SandboxRunnerService,
)

POP_WAIT_S = 2
RETRY_AFTER_S = 5
MAX_CRASHES = 3
# Số container mở sẵn cho mỗi ngôn ngữ đang có người nộp. Mỗi cái chỉ chiếm vài MB khi chờ.
SPARE_CONTAINERS = 1
CRASH_NOTE = "[Bài làm container chấm bài ngừng hoạt động, đã thử lại nhiều lần.]"

log = logging.getLogger(__name__)


class JudgeWorker:
    def __init__(
        self,
        queue: JudgeQueue,
        sessions: sessionmaker[Session],
        sandbox: SandboxRunnerService,
        config: SandboxConfigStore,
        machine: Machine,
    ) -> None:
        self.queue = queue
        self.sessions = sessions
        self.sandbox = sandbox
        self.config = config
        self.machine = machine
        self.host = socket.gethostname()
        self.name = f"{self.host}:{os.getpid()}"
        self.warned: str | None = None
        self.stopping = threading.Event()

    def run(self, concurrency: int) -> None:
        """Chấm tới khi người dùng bấm Ctrl+C, rồi chờ các bài đang chấm dở."""
        threads = [
            threading.Thread(target=self._loop, name=f"judge-{number}", daemon=True)
            for number in range(1, concurrency + 1)
        ]
        for thread in threads:
            thread.start()
        try:
            while True:
                self._announce(concurrency)
                time.sleep(ANNOUNCE_EVERY_S)
        except KeyboardInterrupt:
            log.info("Đang chấm nốt bài dở rồi dừng. Bấm Ctrl+C lần nữa để dừng ngay.")
            self.stopping.set()
        # Trên Windows, join() không để Ctrl+C lần hai lọt vào nên phải ngủ từng quãng ngắn.
        while any(thread.is_alive() for thread in threads):
            time.sleep(0.2)
        self.sandbox.shutdown()
        with suppress(RedisError):  # không xóa được thì một phút sau cũng tự hết hạn
            self.config.withdraw(self.name)

    def _announce(self, concurrency: int) -> None:
        """Báo cho trang quản trị biết sức của máy này, và nhắc khi cấu hình đang dùng quá sức máy."""
        with suppress(RedisError):  # các luồng chấm cũng đang gặp lỗi này và đã ghi vào nhật ký
            self.config.announce(self.name, self.host, self.machine, concurrency)
            problem = self.config.beyond_hardware(self.config.load().limits)
            if problem and problem != self.warned:
                log.warning("Cấu hình đang dùng quá sức máy: %s", problem)
            self.warned = problem

    def _loop(self) -> None:
        while not self.stopping.is_set():
            try:
                self.sweep()
                submission_id = self.queue.pop(POP_WAIT_S)
                if submission_id:
                    self.process(submission_id)
            except RedisError as error:
                self._pause("Mất kết nối Redis", error)
            except OperationalError as error:
                self._pause("Mất kết nối PostgreSQL", error)
            except SandboxError as error:
                self._pause("Docker chưa chấm được bài", error)
            except Exception:
                # Bài vẫn là PENDING nên lần tìm bài bị rơi kế tiếp sẽ đẩy lại.
                log.exception("Lỗi chưa lường trước")

    def _pause(self, problem: str, error: Exception) -> None:
        log.error("%s, thử lại sau %d giây: %s", problem, RETRY_AFTER_S, error)
        self.stopping.wait(RETRY_AFTER_S)

    def sweep(self) -> None:
        """Đẩy lại những bài bị rơi khỏi hàng đợi, ví dụ Redis khởi động lại hoặc worker khác bị tắt ngang."""
        if not self.queue.start_sweep():
            return
        with self.sessions() as db:
            pending = pending_submissions(db)
        count = self.queue.requeue_lost(pending)
        if count:
            log.info("Đẩy lại %d bài chưa chấm vào hàng đợi", count)

    def process(self, submission_id: UUID) -> None:
        """Chấm một bài. Docker không dùng được thì trả bài về đầu hàng rồi ném SandboxError."""
        if not self.queue.claim(submission_id):
            return  # Bài nằm hai lần trong hàng đợi và worker khác đang chấm.
        try:
            try:
                self._judge(submission_id)
            finally:
                self.queue.release(submission_id)
        except ContainerCrashed as error:
            log.warning("%s làm chết container, chấm lại sau: %s", submission_id, error)
            self.queue.push(submission_id)
        except SandboxError:
            self.queue.push_first(submission_id)
            raise

    def _judge(self, submission_id: UUID) -> None:
        with self.sessions() as db:
            job = load_job(db, submission_id)
        if job is None:
            return
        started = time.perf_counter()
        self.sandbox.limits = self._limits()
        try:
            result = self.sandbox.judge(
                job.source_code, job.language, job.cases, job.time_limit_ms, job.memory_limit_kb
            )
        except ContainerCrashed:
            # Trạng thái khác thì không bao giờ có, vì bài này cứ chấm là container chết.
            if self.queue.count_crash(submission_id) < MAX_CRASHES:
                raise
            result = _crashed(job)
        with self.sessions() as db:
            save_result(db, job, result)
        log.info("%s %s: %s sau %.1f giây", submission_id, job.language, result.status, time.perf_counter() - started)
        self._fingerprint(submission_id)

    def _limits(self) -> ContainerLimits:
        """Cấu hình mới nhất của quản trị viên. Docker không nhận số CPU nhiều hơn số nhân của máy."""
        limits = self.config.load().limits
        return replace(limits, cpus=min(limits.cpus, self.machine.cpus))

    def _fingerprint(self, submission_id: UUID) -> None:
        """Kết quả chấm đã lưu rồi, nên hỏng ở đây chỉ làm lần quét đạo văn phải tính bù."""
        try:
            with self.sessions() as db:
                save_fingerprint(db, submission_id)
        except Exception:
            log.exception("Chưa tính được dấu vân tay AST của bài %s", submission_id)


def _crashed(job: Job) -> JudgeResult:
    return JudgeResult("RE", None, None, cases=tuple(CaseResult("RE", None, None, CRASH_NOTE) for _ in job.cases))


def _positive(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("phải từ 1 trở lên")
    return number


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m app.worker", description="Chấm bài trong hàng đợi Redis.")
    parser.add_argument(
        "--concurrency", type=_positive, default=settings.JUDGE_CONCURRENCY, help="số bài chấm cùng lúc"
    )
    concurrency = parser.parse_args().concurrency
    sys.stderr.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(threadName)s %(message)s", datefmt="%H:%M:%S")

    sandbox = SandboxRunnerService(spare_containers=SPARE_CONTAINERS)
    try:
        missing = sandbox.docker_client.missing_images(ALL_IMAGES)
        machine = sandbox.docker_client.machine()
    except SandboxError as error:
        log.error("%s", error)
        return 2
    if missing:
        log.error("Chưa dựng image %s. Chạy: docker compose --profile sandbox build", ", ".join(missing))
        return 2

    redis = Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=5, socket_timeout=10)
    log.info("Worker sẵn sàng, chấm cùng lúc %d bài. Bấm Ctrl+C để dừng.", concurrency)
    try:
        JudgeWorker(JudgeQueue(redis), SessionLocal, sandbox, SandboxConfigStore(redis), machine).run(concurrency)
    except KeyboardInterrupt:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
