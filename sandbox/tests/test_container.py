"""Phần giao thức giữa Worker và container, dùng một lệnh docker giả."""
import sys
import time
from pathlib import Path

import pytest

from sandbox import container as container_module
from sandbox.container import ContainerCrashed, ContainerLimits, DockerClient, Machine, SandboxError

FAKE_DOCKER = f'"{Path(sys.executable).as_posix()}" "{Path(__file__).with_name("fake_docker.py").as_posix()}"'
OPTIONS = {"cwd": "/work/run", "cpu_ms": 100, "wall_ms": 100, "memory_kb": 1024, "stack_kb": 512}


@pytest.fixture
def start(monkeypatch: pytest.MonkeyPatch):
    opened = []

    def open_container(scenario: str):
        monkeypatch.setenv("FAKE_DOCKER", scenario)
        opened.append(DockerClient(FAKE_DOCKER).start("image", ContainerLimits()))
        return opened[-1]

    yield open_container
    for container in opened:
        container.close()


def test_reply_is_read_by_length_so_programs_cannot_forge_it(start) -> None:
    container = start("ok")
    container.put("/work/src/main.c", b"dong 1\ndong 2\n")
    outcome = container.execute(["/work/bin/main", "a b"], stdin=b"3 5\n\0\xff", **OPTIONS)

    assert (outcome.reason, outcome.exit_code, outcome.signal) == ("signal", -1, 11)
    assert (outcome.cpu_ms, outcome.wall_ms, outcome.memory_kb) == (7, 9, 1500)
    assert outcome.stdout == b"DONE exit 0 0 0 0 0 0 0 0\n3 5\n\0\xff"
    assert outcome.stdout_size == len(outcome.stdout) + 5
    assert outcome.stderr == b"/work/bin/main\na b\n"


def test_docker_not_running(start) -> None:
    with pytest.raises(SandboxError, match="Cannot connect to the Docker daemon") as error:
        start("no-daemon")
    assert not isinstance(error.value, ContainerCrashed)  # không phải tại bài nộp


def test_docker_not_installed() -> None:
    with pytest.raises(SandboxError, match="Không gọi được Docker"):
        DockerClient("khong-co-lenh-nay").start("image", ContainerLimits())
    with pytest.raises(SandboxError, match="Không gọi được Docker"):
        DockerClient("khong-co-lenh-nay").missing_images({"image"})


def test_outdated_image_is_reported(start) -> None:
    with pytest.raises(SandboxError, match="cần dựng lại"):
        start("old-image")


def test_container_dies_while_running(start) -> None:
    container = start("dies")
    with pytest.raises(ContainerCrashed, match="No space left on device"):
        container.execute(["x"], **OPTIONS)


def test_container_that_died_while_waiting_is_not_blamed_on_the_submission(start) -> None:
    container = start("dies-idle")
    container._process.wait(10)
    assert not container.alive
    with pytest.raises(SandboxError, match="container was removed") as error:
        for _ in range(100):  # vài lần ghi đầu có thể còn nằm trong bộ đệm của ống dẫn
            container.put("/work/src/main.c", b"x" * 65536)
    assert not isinstance(error.value, ContainerCrashed)


def test_container_that_never_answers_is_killed(start, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(container_module, "REPLY_GRACE_S", 0.5)
    container = start("hangs")
    started = time.monotonic()
    with pytest.raises(ContainerCrashed):
        container.execute(["x"], **OPTIONS)
    assert time.monotonic() - started < 10


def test_isolation_flags() -> None:
    command = DockerClient("docker").run_command("ten", "image", ContainerLimits(0.5, 256, 1000, 32))
    line = " ".join(command)

    assert command[-1] == "image"
    for flag in (
        "--rm", "--network none", "--ipc none", "--cpus 0.5", "--memory 256m", "--memory-swap 256m",
        "--pids-limit 32", "--user 10001:10001", "--cap-drop ALL", "--security-opt no-new-privileges",
        "--read-only", "--pull never", "--sysctl kernel.shm_rmid_forced=1",
    ):  # fmt: skip
        assert flag in line
    assert not any(part in command for part in ("--volume", "-v", "--mount", "--privileged"))


def test_size_of_the_judging_machine() -> None:
    assert DockerClient(FAKE_DOCKER).machine() == Machine(cpus=4, memory_mb=3846)


def test_docker_command_comes_from_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SANDBOX_DOCKER", "wsl -d Ubuntu -u root -e docker")
    assert DockerClient().command == ["wsl", "-d", "Ubuntu", "-u", "root", "-e", "docker"]
    monkeypatch.delenv("SANDBOX_DOCKER")
    assert DockerClient().command == ["docker"]
