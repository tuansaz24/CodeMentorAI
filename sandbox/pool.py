"""Mở sẵn container để bài nộp không phải chờ Docker khởi động."""
import threading
from collections import defaultdict, deque
from concurrent.futures import Future, ThreadPoolExecutor

from sandbox.container import Container, ContainerLimits, DockerClient, SandboxError

# Đủ để mở và đóng container cho nhiều bài cùng lúc. Các luồng này chỉ ngồi chờ Docker, không tốn CPU.
BACKGROUND_THREADS = 8


class ContainerPool:
    """Mở một container mất gần một giây, thường lâu hơn cả lúc chấm. Vì vậy mỗi lần lấy một container ra dùng
    thì mở luôn cái kế tiếp cùng loại ở nền. Container mở sẵn chưa chạy gì, và vẫn chỉ dùng cho một bài rồi xóa.
    """

    def __init__(self, docker: DockerClient, spare: int = 1) -> None:
        self._docker = docker
        self._spare = spare
        self._limits: ContainerLimits | None = None
        self._spares: dict[str, deque[Future[Container]]] = defaultdict(deque)
        self._lock = threading.Lock()
        self._background = ThreadPoolExecutor(BACKGROUND_THREADS, "container")

    def start(self, image: str, limits: ContainerLimits) -> Container:
        with self._lock:
            if limits != self._limits:  # quản trị viên vừa đổi cấu hình, container mở sẵn không còn đúng nữa
                self._drop_spares()
                self._limits = limits
            spares = self._spares[image]
            spare = spares.popleft() if spares else None
            while len(spares) < self._spare:
                spares.append(self._background.submit(self._docker.start, image, limits))
        return _usable(spare) or self._docker.start(image, limits)

    def close_later(self, container: Container) -> None:
        """Đóng ở nền để trả kết quả ngay, khỏi chờ Docker dọn xong."""
        self._background.submit(container.close)

    def shutdown(self) -> None:
        with self._lock:
            self._drop_spares()
        self._background.shutdown()

    def _drop_spares(self) -> None:
        for spares in self._spares.values():
            for spare in spares:
                self._background.submit(_discard, spare)
        self._spares.clear()


def _usable(spare: Future[Container] | None) -> Container | None:
    """Container mở sẵn, nếu có và còn sống. Docker có thể đã khởi động lại từ lúc mở."""
    if spare is None:
        return None
    try:
        container = spare.result()
    except SandboxError:
        return None
    if container.alive:
        return container
    container.close()
    return None


def _discard(spare: Future[Container]) -> None:
    try:
        spare.result().close()
    except SandboxError:
        pass  # chưa mở được thì không có gì để đóng
