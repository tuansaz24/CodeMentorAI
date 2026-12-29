"""Thử lời nhắc trên mô hình thật: độ phức tạp có đúng không, có lỡ viết lời giải không.

    $env:GEMINI_API_KEY = "khóa của bạn"
    python -m analysis_engine.evaluation.prompt_check
    python -m analysis_engine.evaluation.prompt_check --ollama qwen2.5-coder

Mỗi bài hỏi đúng một lần và chưa lọc gì, nên con số in ra là chất lượng của chính lời nhắc. Sửa prompt.py thì chạy lại
để so trước và sau.
"""

import argparse
import os
import re
import sys
import time
from collections.abc import Sequence
from dataclasses import dataclass

from pydantic import ValidationError

from ..feedback import Feedback
from ..llm import Gemini, LLMUnavailable, Ollama, Provider
from ..prompt import ReviewContext, build_prompt
from ..structure import summarize
from .prompt_cases import CASES, PromptCase

LIMIT_MS = 1000
PAUSE = 5  # giây nghỉ giữa hai lần hỏi Gemini, vì gói miễn phí giới hạn số lượt mỗi phút


@dataclass(frozen=True)
class Result:
    case: PromptCase
    feedback: Feedback | None  # None là trả lời sai khuôn

    @property
    def right_big_o(self) -> bool:
        return self.feedback is not None and _plain(self.feedback.time_complexity) in map(_plain, self.case.big_o)

    @property
    def has_code(self) -> bool:
        return self.feedback is not None and self.feedback.contains_solution()


def _plain(big_o: str) -> str:
    """O(N²), O(n**2) và O(n^2) là một."""
    text = big_o.lower().replace("²", "^2").replace("³", "^3").replace("√n", "sqrt(n)").replace("**", "^")
    return re.sub(r"log_?2|log₂", "log", re.sub(r"[\s*·×]", "", text))


def context_of(case: PromptCase) -> ReviewContext:
    return ReviewContext(
        title=case.title,
        description=case.description,
        time_limit_ms=LIMIT_MS,
        memory_limit_kb=65536,
        language=case.language,
        source_code=case.source,
        status=case.status,
        runtime_ms=LIMIT_MS + 4 if case.status == "TLE" else 40,
        memory_kb=9000,
        structure=summarize(case.source, case.language),
    )


def check(case: PromptCase, provider: Provider) -> Result:
    try:
        return Result(case, Feedback.model_validate_json(provider.ask(build_prompt(context_of(case)))))
    except ValidationError:
        return Result(case, None)


def report(results: Sequence[Result]) -> str:
    lines = ["| Bài | Chấm | Độ phức tạp đúng | AI trả lời | Khớp | Lẫn mã |", "|---|---|---|---|---|---|"]
    for r in results:
        answer = r.feedback.time_complexity if r.feedback else "sai khuôn"
        cells = [r.case.name, r.case.status, r.case.big_o[0], answer, _yes(r.right_big_o), _yes(r.has_code)]
        lines.append(f"| {' | '.join(cells)} |")
    total = len(results)
    lines += [
        "",
        f"Đúng khuôn {sum(r.feedback is not None for r in results)}/{total}, "
        f"đúng độ phức tạp {sum(r.right_big_o for r in results)}/{total}, "
        f"lẫn mã {sum(r.has_code for r in results)}/{total}.",
    ]
    # Có gợi mở hay không, có bịa lỗi hay không thì phải đọc, máy không chấm được.
    for r in results:
        if r.feedback:
            flaws = [f"- {flaw}" for flaw in r.feedback.logic_flaws] or ["- (không nêu chỗ hổng nào)"]
            lines += ["", f"**{r.case.name}**", "", *flaws, f"- Câu hỏi: {r.feedback.optimization_hint}"]
    return "\n".join(lines)


def _yes(value: bool) -> str:
    return "có" if value else "không"


def main() -> None:
    parser = argparse.ArgumentParser(description="Thử lời nhắc của trợ giảng AI trên mô hình thật.")
    parser.add_argument("--gemini", default="gemini-3.5-flash-lite", metavar="MÔ_HÌNH")
    parser.add_argument("--ollama", metavar="MÔ_HÌNH", help="dùng mô hình này trên Ollama thay cho Gemini")
    options = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if options.ollama:
        provider = Ollama(options.ollama, os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"))
    elif key := os.getenv("GEMINI_API_KEY"):
        provider = Gemini(options.gemini, key)
    else:
        sys.exit("Chưa có khóa. Đặt biến môi trường GEMINI_API_KEY, hoặc dùng --ollama qwen2.5-coder.")

    results = []
    try:
        for number, case in enumerate(CASES, 1):
            if number > 1 and not options.ollama:
                time.sleep(PAUSE)
            print(f"{number}/{len(CASES)} {case.name}", file=sys.stderr)
            results.append(check(case, provider))
    except LLMUnavailable as error:
        sys.exit(str(error))
    print(report(results))


if __name__ == "__main__":
    main()
