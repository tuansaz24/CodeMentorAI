"""Cách biên dịch và chạy từng ngôn ngữ trong container (Bảng 1.6 báo cáo)."""
import re
from dataclasses import dataclass

SRC_DIR = "/work/src"
BIN_DIR = "/work/bin"
RUN_DIR = "/work/run"


@dataclass(frozen=True)
class Language:
    name: str
    image: str
    source_name: str
    compile: tuple[str, ...]
    run: tuple[str, ...]
    # Bộ nhớ máy ảo tự dùng, cộng thêm ngoài giới hạn của bài tập để không báo MLE oan.
    extra_memory_kb: int = 0
    # Dấu hiệu trong stderr cho biết chương trình chết vì xin bộ nhớ không được.
    out_of_memory: bytes | None = None


@dataclass(frozen=True)
class Program:
    """Một mã nguồn cụ thể: tên tệp, và tên lớp chứa hàm main nếu là Java."""

    language: Language
    source_name: str
    main_class: str = ""

    def compile_command(self) -> list[str]:
        return [part.format(source=self.source_name) for part in self.language.compile]

    def run_command(self, memory_kb: int) -> list[str]:
        return [part.format(main_class=self.main_class, memory_kb=memory_kb) for part in self.language.run]


LANGUAGES = {
    language.name: language
    for language in (
        Language(
            name="c",
            image="codementor-sandbox-cpp",
            source_name="main.c",
            compile=("gcc", "-O2", "-std=gnu17", "-pipe", "-o", f"{BIN_DIR}/main", "{source}", "-lm"),
            run=(f"{BIN_DIR}/main",),
        ),
        Language(
            name="cpp",
            image="codementor-sandbox-cpp",
            source_name="main.cpp",
            # Đổi -O2 hay -std thì phải đổi cả trong Dockerfile, nếu không <bits/stdc++.h> dịch sẵn bị bỏ qua.
            compile=("g++", "-O2", "-std=gnu++17", "-pipe", "-o", f"{BIN_DIR}/main", "{source}"),
            run=(f"{BIN_DIR}/main",),
            out_of_memory=b"std::bad_alloc",
        ),
        Language(
            name="java",
            image="codementor-sandbox-java",
            source_name="Main.java",
            compile=(
                "javac",
                # Ba cờ này chỉ để javac khởi động nhanh: nạp sẵn lớp (Dockerfile tạo tệp .jsa) và bớt tầng tối ưu.
                "-J-XX:SharedArchiveFile=/opt/javac.jsa",
                "-J-XX:+UseSerialGC",
                "-J-XX:TieredStopAtLevel=1",
                "-proc:none", "-encoding", "UTF-8", "-d", BIN_DIR, "{source}",
            ),  # fmt: skip
            run=(
                "java",
                "-Xmx{memory_kb}k",
                # Đủ cho đệ quy sâu khoảng 200.000 tầng. Khi tràn, JVM tốn ba tới sáu lần số này, để lớn hơn
                # thì đệ quy vô hạn sẽ ra MLE thay vì RE.
                "-Xss16m",
                "-XX:+UseSerialGC",
                "-XX:-UsePerfData",
                "-cp",
                BIN_DIR,
                "{main_class}",
            ),
            # Máy ảo không làm gì đã dùng khoảng 40 MB, lúc đệ quy vô hạn lên tới 136 MB. Dữ liệu của bài thì -Xmx đã giữ.
            extra_memory_kb=128 * 1024,
            out_of_memory=b"java.lang.OutOfMemoryError",
        ),
        Language(
            name="python",
            image="codementor-sandbox-python",
            source_name="main.py",
            # Python không có pha biên dịch, bước này chỉ bắt lỗi cú pháp để báo CE thay vì RE.
            compile=("python3", "-m", "py_compile", "{source}"),
            run=("python3", f"{SRC_DIR}/main.py"),
            out_of_memory=b"MemoryError",
        ),
    )
}


def prepare(code: str, language: str) -> Program:
    spec = LANGUAGES[language]
    if spec.name != "java":
        return Program(spec, spec.source_name)
    source_class, main_class = java_classes(code)
    return Program(spec, f"{source_class}.java", main_class)


_JAVA_COMMENT_OR_TEXT = re.compile(
    r'//[^\n]*|/\*.*?\*/|"""(?:\\.|[^\\])*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'', re.S
)
_JAVA_TOKEN = re.compile(
    r"(?P<brace>[{}])"
    r"|(?P<public>\bpublic\s+(?:\w+\s+)*?)?\b(?:class|interface|enum|record)\s+(?P<type>[\w$]+)"
    r"|(?P<main>\bstatic\s+(?:\w+\s+)*void\s+main\s*\()"
)
_JAVA_PACKAGE = re.compile(r"\bpackage\s+([\w.]+)\s*;")
_JAVA_MAX_NAME = 100


def java_classes(code: str) -> tuple[str, str]:
    """Trả về (lớp đặt tên cho tệp nguồn, lớp chứa hàm main).

    javac bắt tên tệp trùng với lớp `public`, còn sinh viên đặt tên lớp tùy ý, nên phải đọc từ mã nguồn.
    """
    code = _JAVA_COMMENT_OR_TEXT.sub(" ", code)
    public = first = current = None
    with_main = []
    depth = 0
    for token in _JAVA_TOKEN.finditer(code):
        if token["brace"]:
            depth += 1 if token["brace"] == "{" else -1
        elif token["main"]:
            if depth == 1 and current:
                with_main.append(current)
        elif depth == 0 and len(token["type"]) <= _JAVA_MAX_NAME:
            current = token["type"]
            first = first or current
            if token["public"]:
                public = public or current

    if public in with_main or not with_main:
        main_class = public or first or "Main"
    else:
        main_class = with_main[0]
    package = _JAVA_PACKAGE.search(code)
    prefix = f"{package[1]}." if package else ""
    return public or main_class, prefix + main_class
