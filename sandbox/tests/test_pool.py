"""Container mở sẵn: lấy ra dùng, mở bù, bỏ cái không dùng được nữa. Docker được đóng thế."""
import threading
import time
from dataclasses import replace

import pytest

from sandbox.container import ContainerLimits, SandboxError
from sandbox.pool import ContainerPool

LIMITS = ContainerLimits()


class FakeContainer:
    def __init__(self, image: str, limits: ContainerLimits) -> None:
        self.image, self.limits = image, limits
        self.alive = True
        self.closed = False

    def close(self) -> None:
        self.closed = True


class FakeDocker:
    def __init__(self) -> None:
        self.opened: list[FakeContainer] = []
        self.fails_in_background = False

    def start(self, image: str, limits: ContainerLimits) -> FakeContainer:
        if self.fails_in_background and threading.current_thread() is not threading.main_thread():
            raise SandboxError("Docker chưa chạy")
        self.opened.append(FakeContainer(image, limits))
        return self.opened[-1]

    def spare_beside(self, used: FakeContainer) -> FakeContainer:
        """Chờ container mở sẵn cạnh `used` rồi trả về nó."""
        deadline = time.monotonic() + 5
        while len(self.opened) < 2:
            assert time.monotonic() < deadline, "không mở sẵn container nào"
            time.sleep(0.01)
        return next(container for container in self.opened if container is not used)


@pytest.fixture
def docker() -> FakeDocker:
    return FakeDocker()


@pytest.fixture
def pool(docker: FakeDocker):
    pool = ContainerPool(docker)
    yield pool
    pool.shutdown()


def test_next_submission_gets_a_container_that_is_already_open(docker: FakeDocker, pool: ContainerPool) -> None:
    first = pool.start("cpp", LIMITS)
    spare = docker.spare_beside(first)
    assert pool.start("cpp", LIMITS) is spare
    assert pool.start("cpp", LIMITS) not in (first, spare)  # không container nào được dùng hai lần


def test_only_languages_in_use_are_opened_in_advance(docker: FakeDocker, pool: ContainerPool) -> None:
    pool.start("cpp", LIMITS)
    pool.start("java", LIMITS)
    pool.shutdown()
    assert sorted(container.image for container in docker.opened) == ["cpp", "cpp", "java", "java"]


def test_new_limits_apply_to_the_very_next_submission(docker: FakeDocker, pool: ContainerPool) -> None:
    first = pool.start("cpp", LIMITS)
    outdated = docker.spare_beside(first)
    changed = replace(LIMITS, memory_mb=1024)
    assert pool.start("cpp", changed).limits == changed
    pool.shutdown()
    assert outdated.closed and not first.closed  # bài đang chấm dở không bị đụng tới


def test_spare_that_died_while_waiting_is_replaced(docker: FakeDocker, pool: ContainerPool) -> None:
    first = pool.start("cpp", LIMITS)
    spare = docker.spare_beside(first)
    spare.alive = False
    second = pool.start("cpp", LIMITS)
    assert second is not spare and second.alive
    assert spare.closed


def test_spare_that_failed_to_open_does_not_fail_the_submission(docker: FakeDocker, pool: ContainerPool) -> None:
    docker.fails_in_background = True
    first, second = pool.start("cpp", LIMITS), pool.start("cpp", LIMITS)
    assert docker.opened == [first, second]


def test_shutdown_leaves_nothing_open(docker: FakeDocker, pool: ContainerPool) -> None:
    used = pool.start("cpp", LIMITS)
    pool.close_later(used)
    pool.shutdown()
    assert len(docker.opened) == 2
    assert all(container.closed for container in docker.opened)
