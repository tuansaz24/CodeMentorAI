"""Kiểm thử trợ giảng AI và trang cấu hình mô hình qua API (dev/tam). Mô hình và Redis đều là bản giả."""
import json
from types import SimpleNamespace

import fakeredis
import httpx
import pytest
from sqlalchemy import select

from app.models import AIFeedback, Problem, User
from app.services import llm_store

SLOW = """\
n, k = map(int, input().split())
a = list(map(int, input().split()))
for i in range(n):
    for j in range(i + 1, n):
        if a[i] + a[j] == k:
            print(i, j)
"""
RENAMED = SLOW.replace("a[", "day[").replace("a =", "# đặt lại tên\nday =")
FAST = SLOW.replace("range(i + 1, n)", "range(i)")

ANSWER = {
    "time_complexity": "O(n^2)",
    "space_complexity": "O(1)",
    "logic_flaws": ["Hai vòng lặp lồng nhau dễ quá thời gian khi n lớn."],
    "optimization_hint": "Nếu ghi nhớ những số đã duyệt thì còn cần vòng lặp trong không?",
}
GEMINI = "generativelanguage.googleapis.com"


@pytest.fixture()
def redis(monkeypatch):
    server = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(llm_store, "_redis", server)
    monkeypatch.setattr(llm_store.settings, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(llm_store.settings, "GEMINI_API_KEY", "khoa-trong-env")
    return server


@pytest.fixture()
def models(monkeypatch, redis):
    """Hai mô hình giả. Đổi models.gemini hoặc models.ollama thành một lỗi để giả lập mô hình đó hỏng."""
    state = SimpleNamespace(gemini=ANSWER, ollama=ANSWER, calls=[])

    def post(url, *, json: dict, headers, timeout):
        name = "gemini" if GEMINI in url else "ollama"
        reply = getattr(state, name)
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, int):
            return httpx.Response(reply, json={"error": {"message": "API key not valid"} if name == "gemini" else "x"})
        if url.endswith("/api/show"):
            return httpx.Response(200, json={})
        state.calls.append((name, str(json)))
        text = dumps(reply)
        if name == "gemini":
            return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": text}]}}]})
        return httpx.Response(200, json={"message": {"content": text}})

    dumps = json.dumps
    monkeypatch.setattr("analysis_engine.llm.httpx.post", post)
    monkeypatch.setattr("analysis_engine.llm.time.sleep", lambda _seconds: None)
    return state


@pytest.fixture()
def submission(db, add_submission):
    """Bài của sv1 cho bài tập Two Sum: submission(mã nguồn, trạng thái)."""

    def _submission(source=SLOW, status="TLE", owner="sv1"):
        problem = db.scalar(select(Problem).where(Problem.title.like("Two Sum%")))
        user = db.scalar(select(User).where(User.email == f"{owner}@codementor.local"))
        return add_submission(user, problem, source, status)

    return _submission


def ask(client, headers, submission):
    return client.get(f"/api/submissions/{submission.id}/ai-feedback", headers=headers)


# --- Nhận xét ---
def test_lan_dau_hoi_mo_hinh_lan_sau_doc_lai(client, as_user, submission, models, db):
    work = submission()
    first = ask(client, as_user("sv1"), work)
    assert first.status_code == 200 and first.json() == ANSWER
    assert ask(client, as_user("lecturer"), work).json() == ANSWER
    assert len(models.calls) == 1
    prompt = models.calls[0][1]
    assert "Two Sum" in prompt and "TLE" in prompt and "lồng nhau tối đa 2 tầng" in prompt
    saved = db.scalar(select(AIFeedback))
    assert saved.submission_id == work.id and saved.logic_flaws == ANSWER["logic_flaws"]


def test_mo_hinh_biet_test_nao_sai_nhung_khong_biet_test_an(client, as_user, submission, models, db):
    work = submission(status="WA")
    hidden = {"index": 1, "is_hidden": True, "status": "WA", "runtime_ms": 5, "memory_kb": 900}
    public = hidden | {"index": 2, "is_hidden": False, "input_data": "2 9\n4 5", "expected_output": "0 1", "actual_output": "1 0"}
    work.test_results = [hidden, public, public | {"index": 3, "status": "AC", "actual_output": "0 1"}]
    db.commit()
    assert ask(client, as_user("sv1"), work).status_code == 200
    prompt = models.calls[0][1]
    assert "Đúng 1 trên 3 test." in prompt
    assert "2 9" in prompt and "bài làm in ra" in prompt and "1 0" in prompt


def test_bai_cung_cau_truc_dung_lai_nhan_xet(client, as_user, submission, models, redis):
    assert ask(client, as_user("sv1"), submission()).status_code == 200
    assert ask(client, as_user("sv2"), submission(RENAMED, owner="sv2")).json() == ANSWER
    assert len(models.calls) == 1
    ask(client, as_user("sv2"), submission(FAST, owner="sv2"))  # khác một phép tính là phải hỏi lại
    ask(client, as_user("sv2"), submission(SLOW, "WA", owner="sv2"))  # khác kết quả chấm cũng vậy
    assert len(models.calls) == 3
    lifetimes = [redis.ttl(key) for key in redis.scan_iter("llm:feedback:*")]
    assert len(lifetimes) == 3 and all(0 < seconds <= 30 * 24 * 3600 for seconds in lifetimes)


def test_quyen_xem_nhan_xet(client, as_user, submission, models):
    work = submission()
    assert client.get(f"/api/submissions/{work.id}/ai-feedback").status_code == 401
    assert ask(client, as_user("sv2"), work).status_code == 403
    missing = "00000000-0000-4000-8000-000000000000"
    assert client.get(f"/api/submissions/{missing}/ai-feedback", headers=as_user("sv1")).status_code == 404
    assert not models.calls


def test_bai_dang_cho_cham(client, as_user, submission, models):
    r = ask(client, as_user("sv1"), submission(status="PENDING"))
    assert r.status_code == 409 and "chờ chấm" in r.json()["detail"]
    assert not models.calls


def test_het_luot_trong_ngay(client, as_user, submission, models, monkeypatch, redis):
    monkeypatch.setattr(llm_store.settings, "LLM_DAILY_LIMIT", 1)
    old = submission()
    assert ask(client, as_user("sv1"), old).status_code == 200
    r = ask(client, as_user("sv1"), submission(FAST))
    assert r.status_code == 429 and "hết lượt" in r.json()["detail"]
    assert len(models.calls) == 1
    # Bài đã có nhận xét, hoặc cùng cấu trúc với bài đã có, thì vẫn xem được.
    assert ask(client, as_user("sv1"), old).status_code == 200
    assert ask(client, as_user("sv2"), submission(RENAMED, owner="sv2")).status_code == 200
    assert client.get("/api/admin/llm-quota", headers=as_user("admin")).json()["used_today"] == 1


def test_gemini_hong_thi_dung_ollama(client, as_user, submission, models):
    models.gemini = httpx.ConnectError("mất mạng")
    assert ask(client, as_user("sv1"), submission()).json() == ANSWER
    assert [name for name, _ in models.calls] == ["ollama"]


def test_ca_hai_mo_hinh_hong(client, as_user, submission, models, db):
    models.gemini, models.ollama = 400, httpx.ConnectError("chưa bật")
    work = submission()
    r = ask(client, as_user("sv1"), work)
    assert r.status_code == 503 and "thử lại sau" in r.json()["detail"]
    assert "khoa-trong-env" not in r.text and "API key" not in r.text
    assert db.scalar(select(AIFeedback)) is None
    models.gemini = ANSWER
    assert ask(client, as_user("sv1"), work).status_code == 200


def test_chua_co_khoa_thi_noi_ro(client, as_user, submission, models, monkeypatch):
    monkeypatch.setattr(llm_store.settings, "GEMINI_API_KEY", "your_gemini_api_key_here")
    models.ollama = httpx.ConnectError("chưa cài")
    r = ask(client, as_user("sv1"), submission())
    assert r.status_code == 503 and "chưa có khóa Gemini" in r.json()["detail"]


def test_loi_giai_bi_loc_truoc_khi_luu(client, as_user, submission, models, db):
    models.gemini = {**ANSWER, "logic_flaws": ["Bạn quên trường hợp k âm. Sửa: for x in a: seen.add(x)"]}
    assert ask(client, as_user("sv1"), submission()).json()["logic_flaws"] == ["Bạn quên trường hợp k âm."]
    assert db.scalar(select(AIFeedback)).logic_flaws == ["Bạn quên trường hợp k âm."]


def test_mat_redis_thi_tam_dung_nhung_nhan_xet_da_luu_van_xem_duoc(client, as_user, submission, models, monkeypatch):
    old = submission()
    assert ask(client, as_user("sv1"), old).status_code == 200
    server = fakeredis.FakeServer()
    server.connected = False
    monkeypatch.setattr(llm_store, "_redis", fakeredis.FakeRedis(server=server, decode_responses=True))
    assert ask(client, as_user("sv1"), old).status_code == 200
    r = ask(client, as_user("sv1"), submission(FAST))
    assert r.status_code == 503 and "Redis" in r.json()["detail"]
    assert client.get("/api/admin/llm-quota", headers=as_user("admin")).status_code == 503


# --- Cấu hình ---
URL = "/api/admin/llm-quota"
NEW = {"provider": "gemini", "model": "gemini-3.5-flash", "daily_limit": 200, "api_key": "khoa-moi-cua-nhom-9876"}


def test_cau_hinh_mac_dinh_lay_trong_env(client, as_user, models):
    assert client.get(URL, headers=as_user("admin")).json() == {
        "provider": "gemini",
        "model": "gemini-3.5-flash-lite",
        "daily_limit": 500,
        "api_key_masked": "****-env",
        "used_today": 0,
        "updated_at": None,
    }


def test_luu_cau_hinh_moi(client, as_user, models, redis):
    r = client.put(URL, headers=as_user("admin"), json=NEW)
    assert r.status_code == 200
    body = r.json()
    assert (body["model"], body["daily_limit"], body["api_key_masked"]) == ("gemini-3.5-flash", 200, "****9876")
    assert body["updated_at"]
    assert client.get(URL, headers=as_user("admin")).json() == body
    assert "khoa-moi" not in r.text + redis.get(llm_store.CONFIG_KEY)  # khóa không nằm trần trong Redis
    # Lần sau chỉ đổi hạn mức, bỏ trống khóa thì giữ khóa cũ.
    again = {key: value for key, value in NEW.items() if key != "api_key"} | {"daily_limit": 50}
    assert client.put(URL, headers=as_user("admin"), json=again).json()["api_key_masked"] == "****9876"


def test_khoa_sai_thi_giu_cau_hinh_cu(client, as_user, models):
    before = client.get(URL, headers=as_user("admin")).json()
    models.gemini = 400
    r = client.put(URL, headers=as_user("admin"), json=NEW)
    assert r.status_code == 422 and "không nhận khóa API" in r.json()["detail"]
    assert client.get(URL, headers=as_user("admin")).json() == before
    # Google đang không trả lời thì vẫn đổi được hạn mức, vì khóa và mô hình không đổi.
    same_model = {"provider": "gemini", "model": before["model"], "daily_limit": 9}
    assert client.put(URL, headers=as_user("admin"), json=same_model).json()["daily_limit"] == 9


def test_dan_lai_khoa_dang_dung_thi_van_thu(client, as_user, models):
    """Khóa trong .env chưa qua bước thử nào, dán lại ở trang cấu hình là cách để biết vì sao AI không chạy."""
    models.gemini = 403
    same = {"provider": "gemini", "model": "gemini-3.5-flash-lite", "daily_limit": 500, "api_key": "khoa-trong-env"}
    r = client.put(URL, headers=as_user("admin"), json=same)
    assert r.status_code == 422 and "chưa cho dự án của khóa này gọi AI" in r.json()["detail"]


def test_chon_ollama_thi_ma_nguon_khong_ra_khoi_may_chu(client, as_user, submission, models):
    local = {"provider": "ollama", "model": "qwen2.5-coder", "daily_limit": 100}
    models.ollama = 404
    r = client.put(URL, headers=as_user("admin"), json=local)
    assert r.status_code == 422 and "ollama pull qwen2.5-coder" in r.json()["detail"]
    models.ollama = ANSWER
    assert client.put(URL, headers=as_user("admin"), json=local).status_code == 200
    models.ollama = httpx.ReadTimeout("chậm")
    assert ask(client, as_user("sv1"), submission()).status_code == 503
    assert not models.calls  # không quay sang Gemini


def test_doi_jwt_secret_thi_phai_nhap_lai_khoa(client, as_user, models, monkeypatch):
    client.put(URL, headers=as_user("admin"), json=NEW)
    monkeypatch.setattr(llm_store, "_cipher", llm_store.Fernet(llm_store.Fernet.generate_key()))
    assert client.get(URL, headers=as_user("admin")).json()["api_key_masked"] == ""


@pytest.mark.parametrize(
    "change",
    [
        {"provider": "openai"},
        {"model": " "},
        {"model": "../khoa"},
        {"daily_limit": 0},
        {"daily_limit": 10**12},
        {"api_key": "khóa có dấu"},
    ],
)
def test_cau_hinh_khong_hop_le(client, as_user, models, change):
    assert client.put(URL, headers=as_user("admin"), json=NEW | change).status_code == 422


def test_phai_ghi_ro_noi_chay_mo_hinh(client, as_user, models):
    """Thiếu provider mà tự hiểu là gemini thì mã nguồn có thể bị gửi ra ngoài ngoài ý muốn."""
    assert client.put(URL, headers=as_user("admin"), json={"model": "qwen2.5-coder", "daily_limit": 5}).status_code == 422


def test_chi_quan_tri_vien_duoc_cau_hinh(client, as_user, models):
    for who in ("lecturer", "sv1"):
        assert client.get(URL, headers=as_user(who)).status_code == 403
        assert client.put(URL, headers=as_user(who), json=NEW).status_code == 403
    assert client.get(URL).status_code == 401
