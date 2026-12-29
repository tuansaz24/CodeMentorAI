"""Chạy tay sandbox, không cần CSDL hay Redis. Đứng ở thư mục gốc của kho:

python -m sandbox --demo                                    24 bài mẫu: 4 ngôn ngữ, mỗi ngôn ngữ 6 trạng thái
python -m sandbox bai.cpp --input "3 5" --expect "8"        chấm một tệp với một test
python -m sandbox bai.py --input @vao.txt --expect @ra.txt  đọc test từ tệp
"""
import argparse
import sys
import time
from pathlib import Path

from sandbox import ALL_IMAGES, LANGUAGES, Case, JudgeResult, SandboxError, SandboxRunnerService

SAMPLES_DIR = Path(__file__).parent / "samples"
SAMPLE_CASE = Case("3 5\n", "8\n")
SUFFIXES = {".c": "c", ".cpp": "cpp", ".cc": "cpp", ".java": "java", ".py": "python"}
STATUSES = ("AC", "WA", "TLE", "MLE", "CE", "RE")


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m sandbox", description="Chấm thử một bài trong Docker Sandbox.")
    parser.add_argument("source", nargs="?", type=Path, help="tệp mã nguồn (.c, .cpp, .java, .py)")
    parser.add_argument("--input", type=_text, default="", help="dữ liệu vào, hoặc @tệp")
    parser.add_argument("--expect", type=_text, default="", help="kết quả đúng, hoặc @tệp")
    parser.add_argument("--time", type=int, default=1000, help="giới hạn thời gian CPU (ms)")
    parser.add_argument("--memory", type=int, default=65536, help="giới hạn bộ nhớ (KB)")
    parser.add_argument("--demo", action="store_true", help="chạy bộ bài mẫu")
    arguments = parser.parse_args()
    if not arguments.demo and not arguments.source:
        parser.error("cần một tệp mã nguồn, hoặc --demo")

    _load_env_file()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        service = SandboxRunnerService()
        missing = service.docker_client.missing_images(ALL_IMAGES)
        if missing:
            print(f"Chưa dựng image {', '.join(missing)}. Chạy: docker compose --profile sandbox build")
            return 2
        if arguments.demo:
            return run_samples(service)
        language = SUFFIXES.get(arguments.source.suffix.lower())
        if not language:
            parser.error(f"không nhận ra ngôn ngữ của {arguments.source.name}")
        code = arguments.source.read_text(encoding="utf-8")
        case = Case(arguments.input, arguments.expect)
        _show(service.judge(code, language, [case], arguments.time, arguments.memory))
        return 0
    except SandboxError as error:
        print(error)
        return 2


def run_samples(service: SandboxRunnerService) -> int:
    print(f"{'Ngôn ngữ':<10}{'Mong đợi':<10}{'Kết quả':<10}{'CPU (ms)':>9}{'Bộ nhớ (KB)':>13}{'Cả lượt (s)':>13}")
    wrong = 0
    for language in LANGUAGES:
        for status in STATUSES:
            suffix = next(suffix for suffix, name in SUFFIXES.items() if name == language)
            code = (SAMPLES_DIR / f"{status.lower()}{suffix}").read_text(encoding="utf-8")
            started = time.perf_counter()
            result = service.judge(code, language, [SAMPLE_CASE], 1000, 65536)
            seconds = time.perf_counter() - started
            wrong += result.status != status
            print(
                f"{language:<10}{status:<10}{result.status:<10}{_or_dash(result.runtime_ms):>9}"
                f"{_or_dash(result.memory_kb):>13}{seconds:>13.1f}"
                + ("" if result.status == status else "   <- không như mong đợi")
            )
    print("Tất cả đúng như mong đợi." if not wrong else f"{wrong} bài không như mong đợi.")
    return 1 if wrong else 0


def _show(result: JudgeResult) -> None:
    print(f"Trạng thái: {result.status}")
    if result.compile_output:
        print(result.compile_output)
        return
    print(f"Thời gian CPU: {result.runtime_ms} ms\nBộ nhớ: {result.memory_kb} KB\nChương trình in ra:")
    print(result.cases[0].output)


def _or_dash(value: int | None) -> str:
    return "-" if value is None else str(value)


def _text(value: str) -> str:
    return Path(value[1:]).read_text(encoding="utf-8") if value.startswith("@") else value


def _load_env_file() -> None:
    """Đọc SANDBOX_DOCKER trong .env giống như máy chủ, nếu đã cài python-dotenv."""
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")


if __name__ == "__main__":
    sys.exit(main())
