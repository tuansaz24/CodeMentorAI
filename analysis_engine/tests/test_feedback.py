import pytest
from pydantic import ValidationError

from analysis_engine.feedback import GENERAL_HINT, RESPONSE_SCHEMA, Feedback, contains_solution, remove_solution

VALID = {
    "time_complexity": "O(n^2)",
    "space_complexity": "O(1)",
    "logic_flaws": ["Hai vòng lặp lồng nhau khiến chương trình dễ quá thời gian khi n lớn."],
    "optimization_hint": "Nếu bạn ghi nhớ các phần tử đã duyệt qua, liệu còn cần vòng lặp bên trong không?",
}


def test_vi_du_trong_bao_cao_hop_le():
    feedback = Feedback.model_validate(VALID)
    assert feedback.model_dump() == VALID
    assert not feedback.contains_solution()
    assert set(RESPONSE_SCHEMA["required"]) == set(RESPONSE_SCHEMA["properties"]) == set(Feedback.model_fields)


@pytest.mark.parametrize(
    "text, expected",
    [("O(n log n) do sắp xếp trước", "O(n log n)"), ("Khoảng O(n * (m + k)).", "O(n * (m + k))"), ("O(1)", "O(1)")],
)
def test_do_phuc_tap_bo_phan_giai_thich_thua(text, expected):
    assert Feedback.model_validate({**VALID, "time_complexity": text}).time_complexity == expected


@pytest.mark.parametrize(
    "patch",
    [
        {"time_complexity": "tuyến tính"},
        {"time_complexity": "O(n"},
        {"space_complexity": "O(" + "n" * 60 + ")"},
        {"optimization_hint": "Hãy dùng bảng băm."},
        {"logic_flaws": None},
    ],
)
def test_sai_khuon_thi_bi_tu_choi(patch):
    with pytest.raises(ValidationError):
        Feedback.model_validate({**VALID, **patch})


def test_bo_y_rong_va_chi_giu_bon_y_dau():
    flaws = ["a", " ", "b", "c", "d", "e"]
    assert Feedback.model_validate({**VALID, "logic_flaws": flaws}).logic_flaws == ["a", "b", "c", "d"]


@pytest.mark.parametrize(
    "text",
    [
        "Bạn sửa thành:\n```python\nprint(1)\n```",
        "Dùng seen = {} rồi for i, x in enumerate(a): if k - x in seen: return seen[k - x], i",
        "for (int i = 2; i * i <= n; i++) if (n % i == 0) return 0;",
        "Khai báo long long s = 0; rồi cộng s += a[i]; trong vòng lặp",
        "def f(n): return n * f(n - 1)",
    ],
)
def test_nhan_ra_loi_giai_viet_san(text):
    assert contains_solution(text)


@pytest.mark.parametrize(
    "text",
    [
        "Vòng lặp for bên trong chạy lại từ đầu với mỗi phần tử, nên khi n = 100000 sẽ rất chậm.",
        "Thử với n = 1, k = 2 và a = [1, 1]: chương trình in ra gì?",
        "Lệnh return nằm trong vòng lặp nên chỉ xét được phần tử đầu tiên.",
        "Khi b = 0 phép chia a / b sẽ gây lỗi. Bạn kiểm tra điều kiện này ở đâu?",
        "Biến lưu tổng dùng kiểu int; tổng của 10^5 số cỡ 10^9 có vừa không?",
    ],
)
def test_khong_chan_nham_loi_giai_thich(text):
    assert not contains_solution(text)
    assert remove_solution(text) == text


def test_loc_bo_ma_nhung_giu_loi_giai_thich():
    text = "Bạn đang duyệt lại từ đầu. ```\nseen = {}\n``` Có cách nào nhớ các số đã gặp không?"
    assert remove_solution(text) == "Bạn đang duyệt lại từ đầu. Có cách nào nhớ các số đã gặp không?"
    assert remove_solution("Vòng lặp thiếu phần tử cuối. Bạn sửa thành:\n```\nx = 1\n```") == "Vòng lặp thiếu phần tử cuối."
    assert remove_solution("Bạn quên cộng dồn. Viết như sau:\nfor i in range(n):\n    s += a[i]") == "Bạn quên cộng dồn."


def test_nhan_xet_bo_loi_giai_nhung_giu_phan_giai_thich():
    code = "Sửa thành for i in range(n): s += a[i] là xong."
    feedback = Feedback.model_validate({**VALID, "logic_flaws": [f"Tổng bị thiếu phần tử cuối. {code}", code]})
    assert feedback.without_solution().logic_flaws == ["Tổng bị thiếu phần tử cuối."]
    assert feedback.without_solution().optimization_hint == VALID["optimization_hint"]
    only_code = Feedback.model_validate({**VALID, "optimization_hint": "Sao không viết for x in a: s += x nhỉ?"})
    assert only_code.without_solution().optimization_hint == GENERAL_HINT
