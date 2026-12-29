from dataclasses import replace

import pytest

from sandbox.container import ContainerLimits, Outcome, SandboxError
from sandbox.languages import LANGUAGES
from sandbox.runner import RESERVED_KB, TOTAL_RUN_MS, Case, CaseResult, SandboxRunnerService, grade, same_output, summarize, verdict

CLEAN = Outcome("exit", 0, 0, cpu_ms=10, wall_ms=12, memory_kb=2000, stdout=b"8\n", stdout_size=2, stderr=b"")


def judge(outcome: Outcome, language: str = "cpp", expected: str = "8\n") -> str:
    return verdict(outcome, expected, LANGUAGES[language], time_limit_ms=1000, memory_limit_kb=65536)


@pytest.mark.parametrize(
    ("actual", "expected", "same"),
    [
        (b"8", b"8\n", True),
        (b"8  \r\n\r\n\n", b"8\n", True),
        (b"1 2 3\n4", b"1 2 3 \n4\n", True),
        (b"", b"", True),
        (b" 8\n", b"8\n", False),
        (b"1  2\n", b"1 2\n", False),
        (b"1\n\n2\n", b"1\n2\n", False),
        (b"Yes\n", b"YES\n", False),
        ("Đúng".encode(), "Đúng\n".encode(), True),
    ],
)
def test_same_output(actual: bytes, expected: bytes, same: bool) -> None:
    assert same_output(actual, expected) is same


@pytest.mark.parametrize(
    ("changes", "status"),
    [
        ({}, "AC"),
        ({"stdout": b"7\n"}, "WA"),
        # In đúng nhưng phần in thừa quá dài nên đã bị bỏ bớt: vẫn là sai.
        ({"stdout_size": 10**9}, "WA"),
        ({"reason": "cpu"}, "TLE"),
        ({"reason": "wall"}, "TLE"),
        # Kịp in kết quả đúng nhưng tổng thời gian CPU vượt giới hạn.
        ({"cpu_ms": 1001}, "TLE"),
        ({"cpu_ms": 1000}, "AC"),
        ({"reason": "memory"}, "MLE"),
        ({"memory_kb": 65537}, "MLE"),
        ({"reason": "signal", "signal": 9, "exit_code": -1}, "MLE"),
        ({"reason": "signal", "signal": 11, "exit_code": -1}, "RE"),
        ({"exit_code": 1}, "RE"),
        ({"exit_code": 1, "stderr": b"what():  std::bad_alloc"}, "MLE"),
    ],
)
def test_verdict(changes: dict, status: str) -> None:
    assert judge(replace(CLEAN, **changes)) == status


def test_java_gets_extra_memory_for_the_virtual_machine() -> None:
    outcome = replace(CLEAN, memory_kb=65536 + 40_000)
    assert judge(outcome, "java") == "AC"
    assert judge(outcome, "cpp") == "MLE"
    assert judge(replace(outcome, memory_kb=65536 * 3 + 1), "java") == "MLE"


def test_out_of_memory_text_only_matters_when_the_program_failed() -> None:
    printed = replace(CLEAN, stderr=b"MemoryError")
    assert judge(printed, "python") == "AC"
    assert judge(replace(printed, exit_code=1), "python") == "MLE"


def test_failed_case_explains_why() -> None:
    crashed = replace(CLEAN, reason="signal", signal=8, exit_code=-1, stdout=b"", stdout_size=0)
    result = grade(crashed, "8\n", LANGUAGES["c"], 1000, 65536)
    assert result.status == "RE"
    assert "chia cho 0" in result.output

    asleep = replace(CLEAN, reason="wall", cpu_ms=1, wall_ms=5001)
    result = grade(asleep, "8\n", LANGUAGES["c"], 1000, 65536)
    assert (result.status, result.runtime_ms) == ("TLE", 5001)

    python = replace(CLEAN, exit_code=1, stderr=b'  File "/work/src/main.py", line 2\nIndexError: list index out of range')
    output = grade(python, "8\n", LANGUAGES["python"], 1000, 65536).output
    assert 'File "main.py", line 2' in output and "/work" not in output


def test_shown_output_is_short_and_has_no_nul() -> None:
    noisy = replace(CLEAN, stdout=b"\0" + b"x" * 50_000, stdout_size=50_001)
    output = grade(noisy, "8\n", LANGUAGES["c"], 1000, 65536).output
    assert "\0" not in output
    assert len(output) < 5000
    assert "50001 byte" in output


def test_submission_status_is_first_failure_and_measurements_are_maximums() -> None:
    result = summarize(
        [CaseResult("AC", 5, 3000, ""), CaseResult("TLE", 1003, 2000, ""), CaseResult("WA", 7, 9000, ""),
         CaseResult("TLE", None, None, "")]  # fmt: skip
    )
    assert (result.status, result.runtime_ms, result.memory_kb) == ("TLE", 1003, 9000)
    assert summarize([CaseResult("AC", 5, 3000, "")]).status == "AC"
    with pytest.raises(ValueError, match="chưa có test-case"):
        summarize([])


class FakeContainer:
    """Trả lời theo kịch bản, đủ để thử phần điều phối mà không cần Docker."""

    def __init__(self, outcomes: list) -> None:
        self.name = "gia"
        self.limits = ContainerLimits()
        self.outcomes = outcomes
        self.calls: list[dict] = []
        self.files: dict[str, bytes] = {}
        self.closed = False

    def put(self, path: str, content: bytes) -> None:
        self.files[path] = content

    def execute(self, command: list[str], **options) -> Outcome:
        self.calls.append({"command": command, **options})
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def close(self) -> None:
        self.closed = True


class FakeDocker:
    def __init__(self, *outcomes) -> None:
        self.container = FakeContainer(list(outcomes))

    def start(self, image: str, limits: ContainerLimits) -> FakeContainer:
        self.image = image
        self.container.limits = limits
        return self.container


def test_compile_error_skips_tests_and_removes_container() -> None:
    message = b"/work/src/main.c:4:1: error: expected ';'"
    docker = FakeDocker(replace(CLEAN, exit_code=1, stdout=b"", stdout_size=0, stderr=message))
    result = SandboxRunnerService(docker_client=docker).judge("int main(", "c", [Case("", "")], 1000, 65536)

    assert (result.status, result.runtime_ms, result.cases) == ("CE", None, ())
    assert result.compile_output == "main.c:4:1: error: expected ';'"
    assert len(docker.container.calls) == 1
    assert docker.container.closed


def test_expected_output_never_enters_the_container() -> None:
    docker = FakeDocker(CLEAN, CLEAN)
    result = SandboxRunnerService(docker_client=docker).judge("ma nguon", "c", [Case("3 5\r\n", "8\n")], 1000, 65536)

    assert result.status == "AC"
    run = docker.container.calls[1]
    assert run["stdin"] == b"3 5\n"
    sent = [run["stdin"], *docker.container.files.values(), *(part.encode() for part in run["command"])]
    assert not any(b"8\n" in data for data in sent)


def test_wall_clock_is_looser_than_cpu_but_never_beyond_the_container_limit() -> None:
    docker = FakeDocker(CLEAN, CLEAN)
    SandboxRunnerService(docker_client=docker).judge("", "c", [Case("", "8")], 1000, 65536)
    assert (docker.container.calls[1]["cpu_ms"], docker.container.calls[1]["wall_ms"]) == (1000, 5000)

    docker = FakeDocker(CLEAN, CLEAN)
    limits = ContainerLimits(timeout_ms=800)
    SandboxRunnerService(limits, docker).judge("", "c", [Case("", "8")], 1000, 65536)
    assert (docker.container.calls[1]["cpu_ms"], docker.container.calls[1]["wall_ms"]) == (800, 800)


@pytest.mark.parametrize(("language", "available_mb"), [("cpp", 512 - 32), ("java", 512 - 32 - 128)])
def test_problem_limits_larger_than_the_container_are_lowered_and_reported_as_such(language, available_mb) -> None:
    too_big, too_slow = replace(CLEAN, reason="memory"), replace(CLEAN, reason="cpu")
    docker = FakeDocker(CLEAN, too_big, too_slow)
    result = SandboxRunnerService(ContainerLimits(memory_mb=512, timeout_ms=3000), docker).judge(
        "", language, [Case("", "8")] * 2, time_limit_ms=60_000, memory_limit_kb=2 * 1024 * 1024
    )

    run = docker.container.calls[1]
    assert (run["cpu_ms"], run["wall_ms"]) == (3000, 3000)
    assert run["memory_kb"] == 512 * 1024 - RESERVED_KB
    assert f"Vượt giới hạn bộ nhớ {available_mb} MB" in result.cases[0].output
    assert "Vượt giới hạn thời gian 3000 ms" in result.cases[1].output


def test_tests_beyond_the_total_budget_are_not_run() -> None:
    slow = replace(CLEAN, reason="wall", wall_ms=TOTAL_RUN_MS // 2)
    docker = FakeDocker(CLEAN, slow, slow)
    result = SandboxRunnerService(docker_client=docker).judge("", "c", [Case("", "8")] * 5, 1000, 65536)

    assert [case.status for case in result.cases] == ["TLE"] * 5
    assert result.cases[4].runtime_ms is None
    assert len(docker.container.calls) == 3


def test_broken_container_is_an_infrastructure_error_not_a_verdict() -> None:
    docker = FakeDocker(CLEAN, SandboxError("mất container"))
    with pytest.raises(SandboxError):
        SandboxRunnerService(docker_client=docker).judge("", "c", [Case("", "8")], 1000, 65536)
    assert docker.container.closed

    docker = FakeDocker(SandboxError("mất container"))
    with pytest.raises(SandboxError):
        SandboxRunnerService(docker_client=docker).compile("", "c")
    assert docker.container.closed
