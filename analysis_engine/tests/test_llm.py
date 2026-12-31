import json

import httpx
import pytest

from analysis_engine import llm
from analysis_engine.feedback import RESPONSE_SCHEMA, Feedback
from analysis_engine.llm import Gemini, LLMUnavailable, Ollama, ask_for_feedback

ANSWER = {
    "time_complexity": "O(n^2)",
    "space_complexity": "O(1)",
    "logic_flaws": ["Hai vòng lặp lồng nhau dễ quá thời gian khi n lớn."],
    "optimization_hint": "Nếu ghi nhớ những phần tử đã duyệt thì còn cần vòng lặp trong không?",
}
WITH_CODE = {**ANSWER, "optimization_hint": "Sao không dùng for x in a: seen.add(x) nhỉ?"}

UNVERIFIED = (  # https://ai.google.dev/gemini-api/docs/verification
    "Project 123456 must be verified before it can use the Gemini API Free tier. Verify the project at "
    "https://aistudio.google.com/verify?project=123456, or set up billing at https://aistudio.google.com/billing."
)

GEMINI = Gemini("gemini-3.5-flash-lite", "khoa-bi-mat")
OLLAMA = Ollama("qwen2.5-coder", "http://may-chu:11434/")


def gemini_says(answer, status=200):
    text = answer if isinstance(answer, str) else json.dumps(answer, ensure_ascii=False)
    return status, {"candidates": [{"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}]}


def ollama_says(answer):
    return 200, {"message": {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)}}


@pytest.fixture()
def server(monkeypatch):
    """Máy chủ giả: trả lần lượt các câu trả lời đã xếp sẵn và ghi lại từng yêu cầu nhận được."""

    class Server:
        replies: list = []
        requests: list = []

    def post(url, *, json, headers, timeout):
        Server.requests.append((url, json, headers or {}))
        reply = Server.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        status, body = reply
        return httpx.Response(status, json=body) if isinstance(body, dict) else httpx.Response(status, text=body)

    Server.replies, Server.requests = [], []
    monkeypatch.setattr(llm.httpx, "post", post)
    monkeypatch.setattr(llm.time, "sleep", lambda _seconds: None)
    return Server


def test_gemini_gui_dung_khuon_va_khong_de_khoa_trong_dia_chi(server):
    server.replies = [gemini_says(ANSWER)]
    assert ask_for_feedback("đề và bài", [GEMINI]) == Feedback(**ANSWER)
    url, body, headers = server.requests[0]
    assert url == f"{llm.GEMINI_URL}/gemini-3.5-flash-lite:generateContent"
    assert headers == {"x-goog-api-key": "khoa-bi-mat"}
    assert body["generationConfig"]["responseFormat"]["text"]["schema"] == RESPONSE_SCHEMA
    assert body["contents"] == [{"parts": [{"text": "đề và bài"}]}]
    assert "khoa-bi-mat" not in repr(GEMINI) + url


def test_ollama_gui_dung_khuon(server):
    server.replies = [ollama_says(ANSWER)]
    assert ask_for_feedback("đề và bài", [OLLAMA]) == Feedback(**ANSWER)
    url, body, headers = server.requests[0]
    assert (url, headers) == ("http://may-chu:11434/api/chat", {})
    assert body["format"] == RESPONSE_SCHEMA and body["stream"] is False
    assert [message["role"] for message in body["messages"]] == ["system", "user"]


@pytest.mark.parametrize("bad", ["không phải JSON", {**ANSWER, "time_complexity": "nhanh"}, WITH_CODE])
def test_tra_loi_hong_thi_hoi_lai_mot_lan(server, bad):
    server.replies = [gemini_says(bad), gemini_says(ANSWER)]
    assert ask_for_feedback("bài", [GEMINI]) == Feedback(**ANSWER)
    first, second = (body["contents"][0]["parts"][0]["text"] for _, body, _ in server.requests)
    assert first == "bài" and second.startswith("bài\n\nLần trước")


def test_sai_khuon_hai_lan_thi_sang_mo_hinh_du_phong(server):
    server.replies = [gemini_says("hỏng"), gemini_says("vẫn hỏng"), ollama_says(ANSWER)]
    assert ask_for_feedback("bài", [GEMINI, OLLAMA]) == Feedback(**ANSWER)
    assert len(server.requests) == 3


def test_van_viet_ma_sau_khi_nhac_thi_loc_bo_duoc(server):
    server.replies = [gemini_says(WITH_CODE), gemini_says(WITH_CODE)]
    feedback = ask_for_feedback("bài", [GEMINI])
    assert feedback.contains_solution()
    assert not feedback.without_solution().contains_solution()


@pytest.mark.parametrize(
    "reply, reason",
    [
        ((400, {"error": {"message": "API key not valid. Please pass a valid API key."}}), "không nhận khóa"),
        ((401, {"error": {"message": "Request had invalid credentials"}}), "đợi khoảng một phút"),
        ((403, {"error": {"message": UNVERIFIED}}), r"xác minh dự án .*: https://aistudio\.google\.com/verify\?project=123456$"),
        ((403, {"error": {"message": "Free tier is not available"}}), "chưa cho dự án .* Free tier is not available"),
        ((404, {"error": {"message": "models/x is not found"}}), "không có mô hình"),
        ((429, {"error": {"message": "Quota exceeded"}}), "hết lượt"),
        ((400, {"error": {"message": "Unknown name"}}), "lỗi 400: Unknown name"),
        ((200, "<html>cổng đăng nhập wifi</html>"), "không đọc được"),
        ((200, {"promptFeedback": {"blockReason": "SAFETY"}}), "SAFETY"),
        ((200, {"candidates": [{"finishReason": "MAX_TOKENS"}]}), "MAX_TOKENS"),
        (httpx.ReadTimeout("chậm"), "sau 40 giây"),
        (httpx.ConnectError("mất mạng"), "Không kết nối được Gemini"),
    ],
)
def test_loi_cua_gemini_duoc_giai_thich_va_khong_goi_lai(server, reply, reason):
    server.replies = [reply]
    with pytest.raises(LLMUnavailable, match=reason):
        GEMINI.ask("bài")
    assert len(server.requests) == 1


def test_qua_tai_thi_goi_lai_mot_lan(server):
    server.replies = [(503, {"error": {"message": "overloaded"}}), gemini_says(ANSWER)]
    assert json.loads(GEMINI.ask("bài")) == ANSWER
    server.replies = [(503, {"error": {"message": "overloaded"}})] * 2
    with pytest.raises(LLMUnavailable, match="503"):
        GEMINI.ask("bài")


def test_khong_mo_hinh_nao_tra_loi(server):
    server.replies = [httpx.ConnectError("mất mạng"), (404, {"error": "model not found"})]
    with pytest.raises(LLMUnavailable, match="Không mô hình nào"):
        ask_for_feedback("bài", [GEMINI, OLLAMA])
    with pytest.raises(LLMUnavailable):
        ask_for_feedback("bài", [])


def test_thu_gemini_bang_mot_nhan_xet_that(server):
    """Lệnh xem thông tin mô hình vẫn thành công khi dự án chưa được gọi AI, nên phải hỏi thật."""
    server.replies = [gemini_says(ANSWER), gemini_says("hỏng"), gemini_says("vẫn hỏng")]
    GEMINI.check()
    with pytest.raises(LLMUnavailable, match="sai khuôn"):
        GEMINI.check()
    assert {url for url, *_ in server.requests} == {f"{llm.GEMINI_URL}/gemini-3.5-flash-lite:generateContent"}


def test_thu_ollama_khong_phai_cho_mo_hinh_chay(server):
    server.replies = [(200, {"details": {}}), (404, {"error": "x"})]
    OLLAMA.check()
    with pytest.raises(LLMUnavailable, match="ollama pull qwen2.5-coder"):
        OLLAMA.check()
    assert {url for url, *_ in server.requests} == {"http://may-chu:11434/api/show"}
