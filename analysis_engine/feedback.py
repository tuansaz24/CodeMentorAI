"""Ràng buộc đầu ra của trợ giảng LLM: khuôn JSON, kiểm tra hợp lệ và chặn lời giải (mục 1.6.4 và 1.6.6)."""

import re
from collections.abc import Callable
from typing import Annotated

from pydantic import AfterValidator, BaseModel, BeforeValidator, Field

MAX_FLAWS = 4
GENERAL_HINT = "Bạn thử chạy tay chương trình với một bộ dữ liệu thật nhỏ: bước nào cho ra giá trị khác điều bạn nghĩ?"

# Gửi kèm mỗi lần gọi LLM để model chỉ được trả đúng khuôn này.
RESPONSE_SCHEMA = {
    "type": "object",
    "properties": {
        "time_complexity": {"type": "string", "description": "Độ phức tạp thời gian, dạng O(...)"},
        "space_complexity": {"type": "string", "description": "Độ phức tạp bộ nhớ phụ, dạng O(...)"},
        "logic_flaws": {
            "type": "array",
            "items": {"type": "string"},
            "description": f"Tối đa {MAX_FLAWS} chỗ hổng trong tư duy; mảng rỗng nếu không có",
        },
        "optimization_hint": {"type": "string", "description": "Một câu hỏi gợi mở, kết thúc bằng dấu hỏi"},
    },
    "required": ["time_complexity", "space_complexity", "logic_flaws", "optimization_hint"],
}

# Dấu hiệu của câu lệnh. Một dấu hiệu lẻ thường chỉ là nhắc tới cú pháp; từ hai trở lên là đang viết hộ bài.
CODE_MARKS = [
    re.compile(pattern)
    for pattern in (
        r"\bfor\s+\w+(\s*,\s*\w+)*\s+in\s+\w+",
        r"\b(for|while|if|switch)\s*\([^)]*[;<>=!][^)]*\)",
        r"\b(if|while|elif)\s+[^?.]*[\w\])]\s*(==|!=|<=|>=|<|>|\bin\b)\s*[\w\"'\[(][^?.]*:",
        r"\bdef\s+\w+\s*\(",
        r"\breturn\s+[\w(\[\-\"']",
        r"\b(int|long|float|double|char|bool|string|auto|var)\s+\w+\s*=",
        r"[\w\])]\s*(\+=|-=|\*=|/=|\+\+|--)",
        r"[\w\])]\s*=\s*(\{\}|\[\]|[A-Za-z_]\w*\s*[\[(.+\-*/%])",
        r"\w+\.(append|push_back|push|add|put|insert|sort)\s*\(",
        r"\b(print|printf|scanf|input)\s*\(|\bcout\s*<<|\bcin\s*>>|System\.(out|in)",
        r"[;{}]\s*(\n|$)",
    )
]
FENCED_BLOCK = re.compile(r"```.*?(```|$)", re.DOTALL)


def _code_marks(text: str) -> int:
    return sum(bool(mark.search(text)) for mark in CODE_MARKS)


def contains_solution(text: str) -> bool:
    """Đoạn văn có viết sẵn mã nguồn cho sinh viên chép hay không."""
    return "```" in text or _code_marks(text) >= 2


def remove_solution(text: str) -> str:
    """Bỏ khối mã và những câu có viết sẵn mã, giữ lại phần giải thích."""
    text = FENCED_BLOCK.sub("\n```\n", text)  # mỗi khối mã thành một câu riêng để lọc như các câu khác
    sentences = [part.strip() for part in re.split(r"(?<=[.?!:])\s+|\n+", text) if part.strip()]
    kept = _drop(sentences, contains_solution)
    if contains_solution(" ".join(kept)):
        # Đoạn mã bị ngắt thành nhiều câu ở dấu hai chấm hoặc chỗ xuống dòng, mỗi câu chỉ còn một dấu hiệu.
        kept = _drop(sentences, lambda sentence: contains_solution(sentence) or _code_marks(sentence) > 0)
    return " ".join(kept)


def _drop(sentences: list[str], is_code: Callable[[str], bool]) -> list[str]:
    kept: list[str] = []
    for sentence in sentences:
        if not is_code(sentence):
            kept.append(sentence)
        elif kept and kept[-1].endswith(":"):
            kept.pop()  # câu dẫn vào đoạn mã, như "Bạn sửa thành:", không còn nghĩa khi bỏ mã
    return kept


def _big_o(text: str) -> str:
    """Lấy phần O(...) đầu tiên: model hay viết kèm lời giải thích phía sau."""
    start = text.find("O(")
    depth = 0
    for end in range(max(start, 0), len(text)):
        depth += (text[end] == "(") - (text[end] == ")")
        if start >= 0 and end > start and depth == 0:
            return text[start : end + 1]
    raise ValueError("phải có dạng O(...)")


def _main_flaws(flaws: object) -> list[str]:
    if not isinstance(flaws, list):
        raise ValueError("phải là một danh sách")
    return [flaw for flaw in (str(flaw).strip() for flaw in flaws) if flaw][:MAX_FLAWS]


def _question(text: str) -> str:
    if "?" not in text:
        raise ValueError("phải là một câu hỏi gợi mở")
    return text


BigO = Annotated[str, BeforeValidator(_big_o), Field(max_length=50)]


class Feedback(BaseModel):
    """Bốn trường của bảng ai_feedback."""

    time_complexity: BigO
    space_complexity: BigO
    logic_flaws: Annotated[list[Annotated[str, Field(max_length=600)]], BeforeValidator(_main_flaws)]
    optimization_hint: Annotated[str, AfterValidator(_question), Field(max_length=800)]

    def contains_solution(self) -> bool:
        return any(contains_solution(text) for text in (*self.logic_flaws, self.optimization_hint))

    def without_solution(self) -> "Feedback":
        """Bỏ những câu viết sẵn mã. Gợi ý không còn câu hỏi nào thì thay bằng một câu hỏi chung."""
        hint = remove_solution(self.optimization_hint)
        return self.model_copy(
            update={
                "logic_flaws": [kept for flaw in self.logic_flaws if (kept := remove_solution(flaw))],
                "optimization_hint": hint if "?" in hint else GENERAL_HINT,
            }
        )
