"""Khởi động một container chấm bài và nói chuyện với chương trình trông coi trong đó."""
import os
import shlex
import subprocess
import threading
import uuid
from contextlib import contextmanager
from dataclasses import dataclass

PROTOCOL_VERSION = 2
SANDBOX_USER = "10001:10001"
WORK_MOUNT = "/work:rw,exec,nosuid,nodev,size=64m,uid=10001,gid=10001,mode=700"

START_TIMEOUT_S = 30
CLOSE_TIMEOUT_S = 5
# Container phải trả lời trong thời hạn của lệnh cộng thêm chừng này, quá nữa là container hỏng.
REPLY_GRACE_S = 15


class SandboxError(RuntimeError):
    """Docker hoặc container hỏng. Đây không phải lỗi của bài nộp nên không được chấm thành RE."""


class ContainerCrashed(SandboxError):
    """Container chết hoặc không trả lời nữa sau khi đã bắt đầu làm việc với bài nộp, nên có thể là do chính bài đó."""


@dataclass(frozen=True)
class ContainerLimits:
    """Giới hạn cho cả container, quản trị viên chỉnh được (khác giới hạn của từng bài tập)."""

    cpus: float = 1.0
    memory_mb: int = 512
    timeout_ms: int = 10_000
    pids_limit: int = 64


@dataclass(frozen=True)
class Machine:
    """Phần cứng mà Docker dùng được. Với Docker Desktop thì đây là phần đã chia cho máy ảo, nhỏ hơn máy thật."""

    cpus: int
    memory_mb: int


@dataclass(frozen=True)
class Outcome:
    """Số đo của một lệnh chạy trong container. `reason`: exit, signal, cpu, wall hoặc memory."""

    reason: str
    exit_code: int
    signal: int
    cpu_ms: int
    wall_ms: int
    memory_kb: int
    stdout: bytes
    stdout_size: int
    stderr: bytes


class DockerClient:
    """Gọi Docker qua dòng lệnh, nên chạy được với Docker Desktop, Docker trên Linux lẫn Docker trong WSL."""

    def __init__(self, command: str | None = None) -> None:
        self.command = shlex.split(command or os.getenv("SANDBOX_DOCKER") or "docker")

    def start(self, image: str, limits: ContainerLimits) -> "Container":
        return Container(self, image, limits)

    def run_command(self, name: str, image: str, limits: ContainerLimits) -> list[str]:
        memory = f"{limits.memory_mb}m"
        return [
            *self.command, "run", "--rm", "--interactive",
            "--name", name,
            "--label", "codementor=sandbox",
            # Image chỉ được dựng tại chỗ. Thiếu image thì báo lỗi, không tải một image trùng tên trên mạng.
            "--pull", "never",
            "--network", "none",
            "--ipc", "none",
            # Bộ nhớ chia sẻ System V vốn còn lại sau khi tiến trình chết, và sẽ ăn vào phần của test sau.
            "--sysctl", "kernel.shm_rmid_forced=1",
            "--cpus", str(limits.cpus),
            "--memory", memory,
            "--memory-swap", memory,
            "--pids-limit", str(limits.pids_limit),
            "--user", SANDBOX_USER,
            "--cap-drop", "ALL",
            "--security-opt", "no-new-privileges",
            "--read-only",
            "--tmpfs", WORK_MOUNT,
            "--log-driver", "none",
            image,
        ]  # fmt: skip

    def remove(self, name: str) -> None:
        self.call("rm", "--force", name)

    def call(self, *arguments: str, timeout: float = 30) -> subprocess.CompletedProcess[str]:
        try:
            return subprocess.run(
                [*self.command, *arguments],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout,
                creationflags=_NO_WINDOW,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise SandboxError(f"Không gọi được Docker: {error}") from error

    def missing_images(self, images: set[str]) -> list[str]:
        """Những image chưa được dựng. Ném SandboxError khi Docker chưa chạy."""
        result = self.call("image", "ls", "--format", "{{.Repository}}")
        if result.returncode != 0:
            raise SandboxError(f"Docker chưa chạy: {_readable(result.stderr)}")
        return sorted(images - set(result.stdout.split()))

    def machine(self) -> Machine:
        result = self.call("info", "--format", "{{.NCPU}} {{.MemTotal}}")
        if result.returncode != 0:
            raise SandboxError(f"Docker chưa chạy: {_readable(result.stderr)}")
        cpus, memory = result.stdout.split()
        return Machine(int(cpus), int(memory) // 2**20)


_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _readable(message: str) -> str:
    """wsl.exe báo lỗi bằng UTF-16 nên xen giữa các chữ là ký tự NUL."""
    return message.replace("\0", "").strip()


class Container:
    """Một container dùng cho đúng một bài nộp rồi xóa."""

    def __init__(self, docker: DockerClient, image: str, limits: ContainerLimits) -> None:
        self.name = f"codementor-{uuid.uuid4().hex[:16]}"
        self.limits = limits
        self._docker = docker
        self._used = False
        try:
            self._process = subprocess.Popen(
                docker.run_command(self.name, image, limits),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=_NO_WINDOW,
                # Ctrl+C ở cửa sổ worker không được làm chết container đang chấm.
                start_new_session=True,
            )
        except OSError as error:
            raise SandboxError(f"Không gọi được Docker: {error}") from error
        try:
            with self._deadline(START_TIMEOUT_S):
                ready = self._read_line()
            if ready != f"READY {PROTOCOL_VERSION}":
                raise SandboxError(f"Image {image} không khớp phiên bản, cần dựng lại (nhận được {ready!r})")
        except BaseException:
            self.kill()
            self._close_pipes()
            raise

    @property
    def alive(self) -> bool:
        return self._process.poll() is None

    def put(self, path: str, content: bytes) -> None:
        self._send(f"FILE {path} {len(content)}\n".encode() + content)

    def execute(
        self,
        command: list[str],
        *,
        cwd: str,
        cpu_ms: int,
        wall_ms: int,
        memory_kb: int,
        stack_kb: int,
        stdin: bytes = b"",
        stdout_limit: int = 64 * 1024,
        stderr_limit: int = 64 * 1024,
    ) -> Outcome:
        numbers = (cpu_ms, wall_ms, memory_kb, stack_kb, stdout_limit, stderr_limit, len(stdin), len(command))
        header = " ".join(("EXEC", cwd, *map(str, numbers)))
        self._used = True
        with self._deadline(wall_ms / 1000 + REPLY_GRACE_S):
            self._send("\n".join((header, *command, "")).encode() + stdin)
            reply = self._read_line().split()
            if len(reply) != 10 or reply[0] != "DONE":
                raise ContainerCrashed(f"Container trả lời sai khuôn: {reply!r}")
            exit_code, signal, cpu, wall, memory, out_kept, out_size, err_kept = map(int, reply[2:])
            return Outcome(
                reason=reply[1],
                exit_code=exit_code,
                signal=signal,
                cpu_ms=cpu,
                wall_ms=wall,
                memory_kb=memory,
                stdout=self._read(out_kept),
                stdout_size=out_size,
                stderr=self._read(err_kept),
            )

    def close(self) -> None:
        """Đóng stdin là chương trình trông coi tự thoát, và `--rm` xóa container."""
        self._close_stdin()
        try:
            self._process.wait(CLOSE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            self.kill()
        self._close_pipes()

    def kill(self) -> None:
        try:
            self._docker.remove(self.name)
        except SandboxError:
            pass
        self._process.kill()
        self._process.wait()

    def _close_stdin(self) -> None:
        try:
            self._process.stdin.close()
        except OSError:
            pass

    def _close_pipes(self) -> None:
        self._close_stdin()
        self._process.stdout.close()
        self._process.stderr.close()

    @contextmanager
    def _deadline(self, seconds: float):
        """Quá hạn thì giết container; lệnh đọc đang chờ sẽ gặp hết dữ liệu và ném SandboxError."""
        timer = threading.Timer(seconds, self.kill)
        timer.daemon = True
        timer.start()
        try:
            yield
        finally:
            timer.cancel()

    def _send(self, data: bytes) -> None:
        try:
            self._process.stdin.write(data)
            self._process.stdin.flush()
        except OSError as error:
            raise self._broken() from error

    def _read_line(self) -> str:
        line = self._process.stdout.readline()
        if not line.endswith(b"\n"):
            raise self._broken()
        return line.decode("utf-8", "replace").rstrip("\n")

    def _read(self, size: int) -> bytes:
        data = self._process.stdout.read(size)
        if len(data) != size:
            raise self._broken()
        return data

    def _broken(self) -> SandboxError:
        try:
            self._process.wait(CLOSE_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            self.kill()
        reason = _readable(self._process.stderr.read().decode("utf-8", "replace"))
        error = ContainerCrashed if self._used else SandboxError
        return error(f"Container dừng đột ngột: {reason or 'không rõ lý do'}")
