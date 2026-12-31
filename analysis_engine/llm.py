"""Gọi mô hình ngôn ngữ: Gemini qua mạng, hoặc Qwen2.5-Coder chạy trên Ollama (mục 1.6.2 của báo cáo)."""

import logging
import re
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx
from pydantic import ValidationError

from .feedback import RESPONSE_SCHEMA, Feedback
from .prompt import SYSTEM_PROMPT

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models"
VERIFY_LINK = re.compile(r"https://aistudio\.google\.com/verify\?project=\w+")
MAX_ANSWERS = 2  # số lần để một model trả lời lại khi trả sai khuôn hoặc viết sẵn mã

WRONG_SHAPE = "\n\nLần trước bạn trả lời sai khuôn. Chỉ trả về JSON đúng khuôn đã cho, không thêm chữ nào ở ngoài."
HAS_CODE = "\n\nLần trước bạn viết cả câu lệnh vào nhận xét. Hãy viết lại chỉ bằng lời, không có câu lệnh nào."
SAMPLE = '<bai_lam ngon_ngu="Python">\nprint(input())\n</bai_lam>\n\nHãy nhận xét bài làm trên.'  # để thử khóa mới

log = logging.getLogger(__name__)


class LLMUnavailable(Exception):
    """Không lấy được câu trả lời của model. Nội dung lỗi viết cho người quản trị, không hiện cho sinh viên."""


class Provider(Protocol):
    def ask(self, prompt: str) -> str:
        """Câu trả lời của model, là một chuỗi JSON theo RESPONSE_SCHEMA."""
        ...

    def check(self) -> None:
        """Báo LLMUnavailable kèm lý do nếu khóa hoặc tên model này chưa dùng được."""
        ...


@dataclass(frozen=True)
class Gemini:
    model: str
    api_key: str = field(repr=False)
    timeout: float = 40

    def ask(self, prompt: str) -> str:
        data = self._call(
            {
                "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "responseFormat": {"text": {"mimeType": "APPLICATION_JSON", "schema": RESPONSE_SCHEMA}}
                },
            }
        )
        answer, *_ = data.get("candidates") or [{}]
        text = "".join(part.get("text", "") for part in answer.get("content", {}).get("parts", []))
        if not text:
            reason = data.get("promptFeedback", {}).get("blockReason") or answer.get("finishReason")
            raise LLMUnavailable(f"Gemini không trả lời, lý do: {reason}.")
        return text

    def check(self) -> None:
        # Phải nhờ nhận xét thật một bài mẫu. Lệnh xem thông tin mô hình chỉ biết khóa có tồn tại, nên vẫn thành công
        # khi Google chưa cho dự án của khóa gọi AI: https://ai.google.dev/gemini-api/docs/troubleshooting
        _ask_until_valid(SAMPLE, self)

    def _call(self, body: dict[str, Any]) -> dict[str, Any]:
        url = f"{GEMINI_URL}/{self.model}:generateContent"
        status, data = _send("Gemini", url, body, self.timeout, {"x-goog-api-key": self.api_key})
        if status == 200:
            return data
        message = data.get("error", {}).get("message", "")
        if link := VERIFY_LINK.search(message):
            raise LLMUnavailable(
                "Google đòi xác minh dự án của khóa này bằng điện thoại rồi mới cho dùng miễn phí. "
                f"Mở trang sau, quét mã QR rồi thử lại: {link.group()}"
            )
        if status == 403:  # khóa đúng nhưng dự án bị chặn, chép lại hay tạo khóa khác trong dự án đó cũng không được
            raise LLMUnavailable(f"Google chưa cho dự án của khóa này gọi AI. Google trả lời: {message}")
        if status == 401 or "API key" in message:
            raise LLMUnavailable(
                "Google không nhận khóa API này. Khóa vừa tạo phải đợi khoảng một phút mới dùng được. "
                "Đợi rồi mà vẫn lỗi thì hãy chép lại khóa từ Google AI Studio."
            )
        if status == 404:
            raise LLMUnavailable(f"Google không có mô hình tên {self.model}, hoặc mô hình này đã ngừng phục vụ.")
        if status == 429:
            raise LLMUnavailable("Khóa Gemini đã hết lượt gọi mà Google cho phép.")
        raise LLMUnavailable(f"Gemini báo lỗi {status}: {message}")


@dataclass(frozen=True)
class Ollama:
    model: str
    base_url: str
    timeout: float = 180  # máy không có GPU cần vài phút cho một nhận xét

    def ask(self, prompt: str) -> str:
        data = self._call(
            "/api/chat",
            {
                "model": self.model,
                "messages": [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
                "format": RESPONSE_SCHEMA,
                "stream": False,
                "options": {"temperature": 0.2, "num_ctx": 8192},  # cửa sổ mặc định cắt mất phần đầu của bài dài
            },
        )
        return data.get("message", {}).get("content", "")

    def check(self) -> None:
        self._call("/api/show", {"model": self.model})

    def _call(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        status, data = _send("Ollama", self.base_url.rstrip("/") + path, body, self.timeout)
        if status == 200:
            return data
        if status == 404:
            raise LLMUnavailable(f"Ollama chưa tải mô hình {self.model}. Chạy lệnh: ollama pull {self.model}")
        raise LLMUnavailable(f"Ollama báo lỗi {status}: {data.get('error', '')}")


def _send(
    name: str, url: str, body: dict[str, Any], timeout: float, headers: dict[str, str] | None = None
) -> tuple[int, dict[str, Any]]:
    """Mã trạng thái và nội dung JSON trả về."""
    try:
        response = httpx.post(url, json=body, headers=headers, timeout=timeout)
        if response.status_code >= 500:  # quá tải tạm thời, thường gọi lại là được
            time.sleep(1)
            response = httpx.post(url, json=body, headers=headers, timeout=timeout)
    except httpx.TimeoutException as error:
        raise LLMUnavailable(f"{name} không trả lời sau {timeout:.0f} giây.") from error
    except (httpx.HTTPError, httpx.InvalidURL) as error:
        raise LLMUnavailable(f"Không kết nối được {name} ({type(error).__name__}).") from error
    try:
        return response.status_code, response.json()
    except ValueError as error:
        raise LLMUnavailable(f"{name} trả về nội dung không đọc được (mã {response.status_code}).") from error


def ask_for_feedback(prompt: str, providers: Iterable[Provider]) -> Feedback:
    """Nhận xét của model đầu tiên trả lời đúng khuôn. Vẫn có thể còn lẫn mã, bên gọi phải lọc."""
    for provider in providers:
        try:
            return _ask_until_valid(prompt, provider)
        except LLMUnavailable as error:
            log.warning("%s: %s", provider, error)
    raise LLMUnavailable("Không mô hình nào trả lời được.")


def _ask_until_valid(prompt: str, provider: Provider) -> Feedback:
    feedback, reminder = None, ""
    for _ in range(MAX_ANSWERS):
        try:
            feedback = Feedback.model_validate_json(provider.ask(prompt + reminder))
        except ValidationError as error:
            log.info("%s trả sai khuôn: %s", provider, error)
            reminder = WRONG_SHAPE
            continue
        if not feedback.contains_solution():
            return feedback
        reminder = HAS_CODE
    if feedback is None:
        raise LLMUnavailable("Trả lời sai khuôn.")
    return feedback
