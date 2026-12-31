"""Chấm thật trong container. Cần Docker và ba image đã dựng, nếu không thì được bỏ qua."""
import textwrap
from concurrent.futures import ThreadPoolExecutor

import pytest

from sandbox import Case, ContainerLimits, JudgeResult, SandboxRunnerService
from sandbox.__main__ import SAMPLE_CASE, SAMPLES_DIR, STATUSES, SUFFIXES
from sandbox.languages import SRC_DIR, prepare

SAMPLES = [
    pytest.param(path, id=f"{SUFFIXES[path.suffix]}-{path.stem}") for path in sorted(SAMPLES_DIR.iterdir())
]


@pytest.fixture(scope="session")
def judged(sandbox: SandboxRunnerService) -> dict[str, JudgeResult]:
    """Chấm cả bộ bài mẫu, ba bài một lúc cho nhanh."""

    def judge(path) -> tuple[str, JudgeResult]:
        code = path.read_text(encoding="utf-8")
        return path.name, sandbox.judge(code, SUFFIXES[path.suffix], [SAMPLE_CASE], 1000, 65536)

    with ThreadPoolExecutor(3) as pool:
        return dict(pool.map(judge, [sample.values[0] for sample in SAMPLES]))


def test_samples_cover_every_language_and_status() -> None:
    assert len(SAMPLES) == 4 * len(STATUSES)


@pytest.mark.parametrize("path", SAMPLES)
def test_sample(judged: dict[str, JudgeResult], path) -> None:
    result = judged[path.name]
    assert result.status == path.stem.upper()
    if result.status == "CE":
        assert "main." in result.compile_output.lower()
        assert "/work" not in result.compile_output
        assert result.runtime_ms is None
    else:
        assert result.memory_kb > 500
        assert result.runtime_ms <= 1100


def run(sandbox: SandboxRunnerService, code: str, *inputs: str, language: str = "python", time_ms: int = 2000):
    cases = [Case(data, "") for data in inputs or ("",)]
    return sandbox.judge(textwrap.dedent(code), language, cases, time_ms, 65536)


def test_each_test_starts_with_an_empty_directory(sandbox: SandboxRunnerService) -> None:
    code = """
        import os
        print(os.listdir("."), input())
        os.makedirs("a/b/c")
        open("a/b/c/nho.txt", "w").write("dap an")
        os.chmod("a/b", 0)
    """
    result = run(sandbox, code, "1", "2", "3")
    assert [case.output for case in result.cases] == ["[] 1\n", "[] 2\n", "[] 3\n"]


def test_processes_left_behind_do_not_reach_the_next_test(sandbox: SandboxRunnerService) -> None:
    code = """
        import os, time
        print(len([p for p in os.listdir("/proc") if p.isdigit()]), flush=True)
        if os.fork() == 0:
            os.setsid()
            time.sleep(60)
    """
    result = run(sandbox, code, "", "", "")
    assert [case.output for case in result.cases] == ["2\n", "2\n", "2\n"]


def test_container_has_no_network_no_root_and_a_read_only_disk(sandbox: SandboxRunnerService) -> None:
    # Nhân linuxkit của Docker Desktop tạo sẵn vài card đường hầm (tunl0, gre0…) trong mọi container. Chúng đều tắt và
    # chương trình không có quyền bật, nên chỉ xét card đang bật.
    code = """
        import glob, os, socket
        flags = {path.split("/")[4]: int(open(path).read(), 16) for path in glob.glob("/sys/class/net/*/flags")}
        print(os.getuid(), [card for card, flag in flags.items() if flag & 1])
        for path in ("/", "/tmp", "/etc", "/dev/shm", "/work/run"):
            try:
                open(os.path.join(path, "thu"), "w").close()
                print(path, "ghi được")
            except OSError as error:
                print(path, error.strerror)
        try:
            socket.create_connection(("1.1.1.1", 53), 2)
            print("ra được mạng")
        except OSError as error:
            print(error.strerror)
    """
    assert run(sandbox, code).cases[0].output.splitlines() == [
        "10001 ['lo']",
        "/ Read-only file system",
        "/tmp Read-only file system",
        "/etc Read-only file system",
        "/dev/shm No such file or directory",
        "/work/run ghi được",
        "Network is unreachable",
    ]


def test_sleeping_program_is_stopped_by_the_clock(sandbox: SandboxRunnerService) -> None:
    short = SandboxRunnerService(ContainerLimits(timeout_ms=700), sandbox.docker_client)
    result = run(short, "import time\ntime.sleep(60)")
    assert result.status == "TLE"
    assert 700 <= result.runtime_ms < 1500


def test_large_input_and_output(sandbox: SandboxRunnerService) -> None:
    data = "\n".join(str(i) for i in range(200_000)) + "\n"
    result = sandbox.judge(
        "import sys\nsys.stdout.write(sys.stdin.read())", "python", [Case(data, data)], 2000, 65536
    )
    assert result.status == "AC"


def test_endless_printing_is_a_timeout(sandbox: SandboxRunnerService) -> None:
    result = run(sandbox, 'int main() { for (;;) puts("x"); }', language="c", time_ms=300)
    assert result.status == "CE"  # thiếu stdio.h
    result = run(sandbox, '#include <stdio.h>\nint main() { for (;;) puts("x"); }', language="c", time_ms=300)
    assert result.status == "TLE"


@pytest.mark.parametrize(
    ("language", "code"),
    [
        pytest.param("c", "int f(volatile int n) { return f(n + 1) + n; } int main() { return f(0); }", id="c"),
        pytest.param(
            "java",
            "class A { static int f(int n) { return f(n + 1) + 1; } public static void main(String[] a) { f(0); } }",
            id="java",
        ),
        pytest.param("python", "def f(n):\n    return f(n + 1) + 1\nf(0)", id="python"),
    ],
)
def test_endless_recursion_is_a_runtime_error(sandbox: SandboxRunnerService, language: str, code: str) -> None:
    """Bốn lần, vì bộ nhớ Java dùng khi tràn ngăn xếp mỗi lần một khác."""
    assert [case.status for case in run(sandbox, code, *[""] * 4, language=language).cases] == ["RE"] * 4


def test_memory_of_all_processes_counts_together(sandbox: SandboxRunnerService) -> None:
    code = """
        #include <stdio.h>
        #include <stdlib.h>
        #include <string.h>
        #include <sys/wait.h>
        #include <unistd.h>
        int main(void)
        {
            int children;
            if (scanf("%d", &children) != 1) return 1;
            while (children--)
                if (fork() == 0) {
                    char *p = malloc(28 << 20);
                    memset(p, 1, 28 << 20);
                    usleep(200000);
                    _exit(p[children]);  /* có đọc lại thì gcc mới không bỏ luôn lệnh malloc */
                }
            while (wait(NULL) > 0);
        }
    """
    assert [case.status for case in run(sandbox, code, "2", "3", language="c").cases] == ["AC", "MLE"]


def test_vietnamese_text_and_class_name(sandbox: SandboxRunnerService) -> None:
    code = """
        import java.util.Scanner;
        public class XinChào {
            public static void main(String[] a) {
                System.out.println("Chào " + new Scanner(System.in).nextLine());
            }
        }
    """
    assert sandbox.judge(code, "java", [Case("Tuấn\n", "Chào Tuấn")], 2000, 65536).status == "AC"


@pytest.mark.parametrize(
    ("language", "code", "extra", "evidence"),
    [
        pytest.param("cpp", "#include <bits/stdc++.h>\n", ("-H", "-fsyntax-only"), b"bits/stdc++.h.gch", id="cpp"),
        pytest.param("java", "class Main {}", ("-J-Xlog:class+load",), b"shared objects file (top)", id="java"),
    ],
)
def test_compiler_uses_what_the_image_prepared(sandbox: SandboxRunnerService, language, code, extra, evidence) -> None:
    """Cờ trong languages.py lệch với Dockerfile thì vẫn chấm đúng, chỉ chậm đi vài lần mà không báo gì."""
    program = prepare(code, language)
    container = sandbox.docker_client.start(program.language.image, sandbox.limits)
    try:
        container.put(f"{SRC_DIR}/{program.source_name}", code.encode())
        outcome = container.execute(
            [*program.compile_command(), *extra],
            cwd=SRC_DIR,
            cpu_ms=20_000,
            wall_ms=20_000,
            memory_kb=512 * 1024,
            stack_kb=64 * 1024,
            stdout_limit=4 << 20,
        )
    finally:
        container.close()
    assert outcome.exit_code == 0, outcome.stderr
    assert evidence in outcome.stdout + outcome.stderr


def test_containers_opened_in_advance_judge_the_same_and_leave_nothing_behind(sandbox: SandboxRunnerService) -> None:
    pooled = SandboxRunnerService(docker_client=sandbox.docker_client, spare_containers=1)
    for number in ("1", "2", "3"):
        result = run(pooled, "import os\nprint(os.listdir('.'), input())", number)
        assert result.cases[0].output == f"[] {number}\n"
    pooled.shutdown()
    left = sandbox.docker_client.call("ps", "--all", "--quiet", "--filter", "label=codementor=sandbox")
    assert left.stdout.split() == []
