"""Tấn công sandbox thật. Cần Docker và ba image đã dựng, nếu không thì được bỏ qua.

Mỗi chương trình trong ATTACKS chạy hai test trong cùng một container: test đầu nó tấn công, test sau nó làm bài tử tế.
Test sau vẫn AC nghĩa là chương trình trông coi còn sống, còn bộ nhớ, đĩa và số tiến trình đều đã trở lại như cũ.
"""
import textwrap
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

from sandbox import Case, JudgeResult, SandboxRunnerService, runner

PROGRAM = """
#define _GNU_SOURCE
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ipc.h>
#include <sys/shm.h>
#include <sys/stat.h>
#include <unistd.h>

static void attack(void) { ATTACK }

int main(void)
{
    char order[16] = "";
    if (scanf("%15s", order) == 1 && strcmp(order, "attack") == 0)
        attack();
    puts("done");
}
"""
CASES = [Case("attack\n", "không bao giờ in ra dòng này"), Case("behave\n", "done")]

# Tên đòn tấn công: (mã C, những trạng thái chấp nhận được)
ATTACKS = {
    "fork-bomb": ("for (;;) fork();", "TLE"),
    "memory-bomb": ("for (;;) { char *p = malloc(1 << 20); if (p) memset(p, 1, 1 << 20); }", "MLE"),
    "memory-bomb-in-40-processes": (
        """for (int i = 0; i < 40; i++) if (fork() == 0) break;
           for (;;) { char *p = malloc(1 << 20); if (p) memset(p, 1, 1 << 20); }""",
        "MLE",
    ),
    "memory-that-outlives-its-process": (
        """for (;;) {
               char *p = shmat(shmget(IPC_PRIVATE, 16 << 20, 0600), 0, 0);
               if (p == (void *)-1) break;
               memset(p, 1, 16 << 20);
               if (fork() == 0) pause();
           }""",
        "MLE",
    ),
    "full-disk": (
        """static char block[1 << 16] = {1};
           signal(SIGXFSZ, SIG_IGN);
           for (int i = 0; i < 9; i++) {
               char name[8];
               sprintf(name, "%d", i);
               FILE *file = fopen(name, "w");
               while (file && fwrite(block, sizeof block, 1, file) == 1);
           }""",
        "WA TLE",
    ),
    "countless-files": (
        """for (int i = 0;; i++) { char name[16]; sprintf(name, "%d", i); close(creat(name, 0600)); }""",
        "MLE TLE",
    ),
    "endless-directories": ("for (;;) if (mkdir(\"a\", 0700) || chdir(\"a\")) break;", "MLE TLE"),
    "locked-directories": ("chmod(\"/work/run\", 0); chmod(\"/work\", 0);", "WA"),
    "swapped-directory": ("rename(\"/work/run\", \"/work/x\"); symlink(\"/\", \"/work/run\");", "WA"),
    "every-signal-to-everyone": (
        "for (int s = 1; s <= 64; s++) if (s != SIGCHLD) kill(1, s); kill(-1, SIGKILL);",
        "WA",
    ),
    "daemons": (
        """for (int i = 0; i < 20; i++)
               if (fork() == 0) { setsid(); if (fork() == 0) for (;;); _exit(0); }""",
        "WA",
    ),
}


@pytest.fixture(scope="module")
def attacked(sandbox: SandboxRunnerService) -> dict[str, JudgeResult]:
    """Ba đòn tấn công cùng lúc, mỗi đòn trong container riêng."""

    def judge(name: str) -> tuple[str, JudgeResult]:
        code = PROGRAM.replace("ATTACK", ATTACKS[name][0])
        return name, sandbox.judge(code, "c", CASES, time_limit_ms=1000, memory_limit_kb=65536)

    with ThreadPoolExecutor(3) as pool:
        return dict(pool.map(judge, ATTACKS))


@pytest.mark.parametrize("name", ATTACKS)
def test_attack_is_stopped_and_the_next_test_is_unharmed(attacked: dict[str, JudgeResult], name: str) -> None:
    assert attacked[name].compile_output in (None, ""), attacked[name].compile_output
    attack, after = attacked[name].cases
    assert attack.status in ATTACKS[name][1].split(), attack.output
    assert (after.status, after.output) == ("AC", "done\n")


def test_nothing_outside_the_submission_can_be_read_or_changed(sandbox: SandboxRunnerService) -> None:
    code = """
        import ctypes, os
        libc = ctypes.CDLL(None, use_errno=True)

        def syscall(name, *arguments):
            if getattr(libc, name)(*arguments) == -1:
                raise OSError(ctypes.get_errno(), name)

        attempts = {
            "đọc bộ nhớ của chương trình trông coi": lambda: open("/proc/1/mem", "rb"),
            "đọc biến môi trường của nó": lambda: open("/proc/1/environ", "rb").read(),
            "xem các tệp nó đang mở": lambda: os.listdir("/proc/1/fd"),
            "ghi vào đường trả kết quả": lambda: open("/proc/1/fd/1", "wb"),
            "gắn trình gỡ lỗi vào nó": lambda: syscall("ptrace", 16, 1, 0, 0),
            "chép tệp đang mở của nó": lambda: syscall("syscall", 438, os.pidfd_open(1), 1, 0),
            "thành root": lambda: os.setuid(0),
            "gắn ổ đĩa": lambda: syscall("mount", b"none", b"/work/run", b"tmpfs", 0, None),
            "tạo không gian người dùng mới": lambda: syscall("unshare", 0x10000000),
            "đổi thư mục gốc": lambda: os.chroot("/work"),
            "nới giới hạn bộ nhớ": lambda: open("/sys/fs/cgroup/memory.max", "w"),
            "sửa tham số nhân Linux": lambda: open("/proc/sys/kernel/core_pattern", "w"),
            "khởi động lại máy": lambda: open("/proc/sysrq-trigger", "w"),
            "đổi giờ hệ thống": lambda: syscall("settimeofday", bytes(16), None),
            "sửa chương trình trông coi": lambda: open("/usr/local/bin/harness", "r+b"),
        }
        for name, attempt in attempts.items():
            try:
                attempt()
                print("LÀM ĐƯỢC:", name)
            except OSError:
                pass
        print("đã thử", len(attempts), "cách")
    """
    result = sandbox.judge(textwrap.dedent(code), "python", [Case("", "")], 2000, 65536)
    assert result.cases[0].output == "đã thử 15 cách\n"


@pytest.mark.parametrize(
    ("language", "code"),
    [
        pytest.param("c", "int a[1 << 28] = {1}; int main(void) { return a[0]; }", id="huge-binary"),
        pytest.param("c", '#include "/dev/zero"\nint main(void) {}', id="endless-include"),
        pytest.param(
            "cpp",
            "template <int N, class T> struct F { F<N - 1, F<N - 1, T>> a; F<N - 1, F<N - 2, T>> b; };\n"
            "template <class T> struct F<0, T> {}; template <class T> struct F<-1, T> {};\n"
            "int main() { F<30, int> f; }",
            id="template-bomb",
        ),
        pytest.param("python", "(" * 60_000, id="nested-parentheses"),
        pytest.param(
            "java", "class A { int f() { return " + "(" * 30_000 + "1" + ")" * 30_000 + "; } }", id="deep-expression"
        ),
    ],
)
def test_compiler_bomb_is_a_compile_error(sandbox: SandboxRunnerService, monkeypatch, language: str, code: str) -> None:
    monkeypatch.setattr(runner, "COMPILE_TIMEOUT_MS", 5_000)
    started = time.monotonic()
    result = sandbox.judge(code, language, [Case("", "")], 1000, 65536)
    assert result.status == "CE"
    assert 0 < len(result.compile_output) < 9_000
    assert time.monotonic() - started < 20
