"""SandboxRunnerService: biên dịch, chạy test-case và kết luận trạng thái một bài nộp (Hình 2.10 và 2.13)."""
from collections.abc import Sequence
from dataclasses import dataclass

from sandbox.container import Container, ContainerLimits, DockerClient, Outcome
from sandbox.languages import LANGUAGES, RUN_DIR, SRC_DIR, Language, Program, prepare
from sandbox.pool import ContainerPool

# Giao diện ngừng chờ sau 90 giây, nên biên dịch và chạy hết các test phải xong trước đó.
COMPILE_TIMEOUT_MS = 30_000
TOTAL_RUN_MS = 45_000
MAX_STACK_KB = 64 * 1024
# Phần bộ nhớ của container dành cho chương trình trông coi, dữ liệu vào và tệp đã biên dịch.
RESERVED_KB = 32 * 1024

# Chương trình được in dư chừng này so với đáp án; quá nữa thì phần sau bị bỏ và bài chắc chắn sai.
EXTRA_OUTPUT_BYTES = 64 * 1024
STDERR_BYTES = 16 * 1024
SHOWN_CHARS = 4_000
SHOWN_COMPILE_CHARS = 8_000

SIGKILL = 9
SIGNALS = {
    4: "SIGILL: gặp lệnh máy không hợp lệ",
    6: "SIGABRT: chương trình tự hủy, thường do assert sai, ngoại lệ không được bắt hoặc ghi hỏng vùng nhớ đã cấp",
    7: "SIGBUS: truy cập vùng nhớ sai cách",
    8: "SIGFPE: phép tính không hợp lệ, thường là chia cho 0",
    11: "SIGSEGV: truy cập vùng nhớ không được phép, thường do chỉ số mảng vượt giới hạn, con trỏ rỗng hoặc đệ quy quá sâu",
    25: "SIGXFSZ: ghi tệp quá lớn",
}


@dataclass(frozen=True)
class Case:
    input_data: str
    expected_output: str


@dataclass(frozen=True)
class CaseResult:
    status: str
    runtime_ms: int | None
    memory_kb: int | None
    # Những gì chương trình in ra; nếu nó dừng bất thường thì kèm lời giải thích và stderr.
    output: str


@dataclass(frozen=True)
class CompileResult:
    ok: bool
    output: str
    container_id: str
    program: Program
    duration_ms: int


@dataclass(frozen=True)
class JudgeResult:
    status: str
    runtime_ms: int | None
    memory_kb: int | None
    cases: tuple[CaseResult, ...] = ()
    compile_output: str | None = None


class SandboxRunnerService:
    """Mỗi bài nộp dùng một container riêng: biên dịch, chạy lần lượt từng test rồi xóa container.

    Đáp án không bao giờ được gửi vào container. Dữ liệu vào của một test chỉ được gửi khi tới lượt test đó.
    """

    network_mode = "none"

    def __init__(
        self,
        limits: ContainerLimits | None = None,
        docker_client: DockerClient | None = None,
        spare_containers: int = 0,
    ) -> None:
        self.limits = limits or ContainerLimits()  # đổi được bất cứ lúc nào, có hiệu lực từ bài kế tiếp
        self.docker_client = docker_client or DockerClient()
        self._pool = ContainerPool(self.docker_client, spare_containers) if spare_containers else None
        self._containers: dict[str, Container] = {}

    def judge(
        self, code: str, language: str, cases: Sequence[Case], time_limit_ms: int, memory_limit_kb: int
    ) -> JudgeResult:
        compiled = self.compile(code, language)
        try:
            if not compiled.ok:
                return JudgeResult("CE", None, None, compile_output=compiled.output)
            return self.run_test_cases(compiled, cases, time_limit_ms, memory_limit_kb)
        finally:
            self.cleanup_container(compiled.container_id)

    def compile(self, code: str, language: str) -> CompileResult:
        program = prepare(code, language)
        container = (self._pool or self.docker_client).start(program.language.image, self.limits)
        self._containers[container.name] = container
        try:
            container.put(f"{SRC_DIR}/{program.source_name}", code.encode("utf-8", "replace"))
            outcome = container.execute(
                program.compile_command(),
                cwd=SRC_DIR,
                cpu_ms=COMPILE_TIMEOUT_MS,
                wall_ms=COMPILE_TIMEOUT_MS,
                memory_kb=container.limits.memory_mb * 1024,
                stack_kb=MAX_STACK_KB,
            )
        except BaseException:
            self.cleanup_container(container.name)
            raise
        ok = outcome.reason == "exit" and outcome.exit_code == 0
        return CompileResult(ok, _compile_message(outcome), container.name, program, outcome.wall_ms)

    def run_test_cases(
        self, compiled: CompileResult, cases: Sequence[Case], time_limit_ms: int, memory_limit_kb: int
    ) -> JudgeResult:
        container = self._containers[compiled.container_id]
        language = compiled.program.language
        # Bài tập được đặt giới hạn rộng hơn container thì container vẫn là mức trần, và lời báo ghi đúng mức đó.
        time_limit_ms = min(time_limit_ms, container.limits.timeout_ms)
        available_kb = container.limits.memory_mb * 1024 - RESERVED_KB - language.extra_memory_kb
        memory_limit_kb = min(memory_limit_kb, available_kb)
        command = compiled.program.run_command(memory_limit_kb)
        # Giới hạn của bài tính theo thời gian CPU. Đồng hồ được nới ra để máy chấm bận không làm bài bị
        # TLE oan, nhưng vẫn phải có để chặn chương trình ngủ hoặc chờ mãi mà không tốn CPU.
        wall_ms = min(container.limits.timeout_ms, 3 * time_limit_ms + 2_000)
        remaining_ms = TOTAL_RUN_MS

        results = []
        for case in cases:
            if remaining_ms <= 0:
                results.append(CaseResult("TLE", None, None, "[Chưa chạy: bài đã dùng hết tổng thời gian chấm.]"))
                continue
            outcome = container.execute(
                command,
                cwd=RUN_DIR,
                cpu_ms=time_limit_ms,
                wall_ms=min(wall_ms, remaining_ms),
                memory_kb=memory_limit_kb + language.extra_memory_kb,
                # Nhỏ hơn giới hạn bộ nhớ để đệ quy vô hạn dừng vì tràn ngăn xếp (RE) chứ không phải MLE.
                stack_kb=min(MAX_STACK_KB, memory_limit_kb // 2),
                stdin=case.input_data.replace("\r\n", "\n").encode("utf-8", "replace"),
                stdout_limit=len(case.expected_output.encode("utf-8", "replace")) + EXTRA_OUTPUT_BYTES,
                stderr_limit=STDERR_BYTES,
            )
            remaining_ms -= outcome.wall_ms
            results.append(grade(outcome, case.expected_output, language, time_limit_ms, memory_limit_kb))
        return summarize(results)

    def cleanup_container(self, container_id: str) -> None:
        container = self._containers.pop(container_id, None)
        if container and self._pool:
            self._pool.close_later(container)
        elif container:
            container.close()

    def shutdown(self) -> None:
        """Đóng các container mở sẵn. Chỉ gọi khi không còn bài nào đang chấm."""
        if self._pool:
            self._pool.shutdown()


def summarize(results: Sequence[CaseResult]) -> JudgeResult:
    """Trạng thái cả bài là lỗi của test sai đầu tiên; thời gian và bộ nhớ là số lớn nhất."""
    if not results:
        raise ValueError("Bài tập chưa có test-case nào")
    return JudgeResult(
        status=next((result.status for result in results if result.status != "AC"), "AC"),
        runtime_ms=max((r.runtime_ms for r in results if r.runtime_ms is not None), default=None),
        memory_kb=max((r.memory_kb for r in results if r.memory_kb is not None), default=None),
        cases=tuple(results),
    )


def grade(
    outcome: Outcome, expected: str, language: Language, time_limit_ms: int, memory_limit_kb: int
) -> CaseResult:
    status = verdict(outcome, expected, language, time_limit_ms, memory_limit_kb)
    output = _shorten(outcome.stdout, outcome.stdout_size, SHOWN_CHARS)
    if status not in ("AC", "WA"):
        errors = _without_paths(_shorten(outcome.stderr, len(outcome.stderr), SHOWN_CHARS))
        reason = f"[{_explain(status, outcome, time_limit_ms, memory_limit_kb)}]"
        output = "\n".join(part.rstrip() for part in (output, reason, errors) if part.strip())
    # Bị cắt vì đồng hồ thì thời gian CPU gần bằng 0, ghi số đó ra sẽ khó hiểu.
    runtime_ms = outcome.wall_ms if outcome.reason == "wall" else outcome.cpu_ms
    return CaseResult(status, runtime_ms, outcome.memory_kb, output)


def verdict(
    outcome: Outcome, expected: str, language: Language, time_limit_ms: int, memory_limit_kb: int
) -> str:
    if outcome.reason == "memory" or outcome.memory_kb > memory_limit_kb + language.extra_memory_kb:
        return "MLE"
    if outcome.reason in ("cpu", "wall") or outcome.cpu_ms > time_limit_ms:
        return "TLE"
    if outcome.reason != "exit" or outcome.exit_code != 0:
        # Chương trình trông coi không gửi SIGKILL trong trường hợp này, nên chỉ có thể là hệ điều hành
        # giết vì hết bộ nhớ.
        out_of_memory = outcome.signal == SIGKILL or (
            language.out_of_memory is not None and language.out_of_memory in outcome.stderr
        )
        return "MLE" if out_of_memory else "RE"
    complete = outcome.stdout_size == len(outcome.stdout)
    return "AC" if complete and same_output(outcome.stdout, expected.encode("utf-8", "replace")) else "WA"


def same_output(actual: bytes, expected: bytes) -> bool:
    """Bỏ qua khoảng trắng cuối dòng và các dòng trống ở cuối, còn lại phải khớp từng ký tự."""
    return _significant_lines(actual) == _significant_lines(expected)


def _significant_lines(data: bytes) -> list[bytes]:
    return [line.rstrip() for line in data.rstrip().splitlines()]


def _explain(status: str, outcome: Outcome, time_limit_ms: int, memory_limit_kb: int) -> str:
    if status == "MLE":
        return f"Vượt giới hạn bộ nhớ {memory_limit_kb / 1024:g} MB"
    if outcome.reason == "wall":
        return f"Chưa kết thúc sau {outcome.wall_ms} ms, có thể chương trình đang ngủ hoặc chờ mãi"
    if status == "TLE":
        return f"Vượt giới hạn thời gian {time_limit_ms} ms"
    if outcome.reason == "signal":
        return f"Chương trình bị dừng vì {SIGNALS.get(outcome.signal, f'tín hiệu {outcome.signal}')}"
    return f"Chương trình kết thúc với mã lỗi {outcome.exit_code}"


def _compile_message(outcome: Outcome) -> str:
    if outcome.reason in ("cpu", "wall"):
        return f"Biên dịch quá {COMPILE_TIMEOUT_MS // 1000} giây nên bị dừng."
    if outcome.reason == "memory":
        return "Biên dịch cần quá nhiều bộ nhớ nên bị dừng."
    output = outcome.stderr + outcome.stdout
    return _without_paths(_shorten(output, len(outcome.stderr) + outcome.stdout_size, SHOWN_COMPILE_CHARS)).strip()


def _shorten(data: bytes, size: int, limit: int) -> str:
    """Đổi ra chữ để hiển thị. PostgreSQL không lưu được ký tự NUL nên phải thay đi."""
    text = data.decode("utf-8", "replace").replace("\0", "\ufffd")
    if len(text) <= limit and size == len(data):
        return text
    return f"{text[:limit]}\n[Đã cắt bớt, tổng cộng {size} byte.]"


def _without_paths(text: str) -> str:
    return text.replace(f"{SRC_DIR}/", "")


ALL_IMAGES = {language.image for language in LANGUAGES.values()}
