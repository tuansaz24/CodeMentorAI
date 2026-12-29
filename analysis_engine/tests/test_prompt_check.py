import json

import pytest

from analysis_engine.evaluation.prompt_cases import CASES
from analysis_engine.evaluation.prompt_check import _plain, check, context_of, report
from analysis_engine.languages import parse

ANSWER = {
    "time_complexity": "O(N²)",
    "space_complexity": "O(1)",
    "logic_flaws": [],
    "optimization_hint": "Có cần duyệt lại từ đầu mỗi lần không?",
}


class Fake:
    def __init__(self, answer):
        self.answer = answer

    def ask(self, prompt):
        assert "<bai_lam" in prompt
        return self.answer if isinstance(self.answer, str) else json.dumps(self.answer)


def test_bai_mau_dung_cu_phap():
    for case in CASES:
        assert not parse(case.source, case.language).has_error, case.name
        assert context_of(case).structure.describe()


@pytest.mark.parametrize(
    "written, expected",
    [("O(N²)", "O(n^2)"), ("O(n * log2 n)", "O(n log n)"), ("O(√n)", "O(sqrt(n))"), ("O(n**2)", "O(n^2)")],
)
def test_cac_cach_viet_cung_mot_do_phuc_tap(written, expected):
    assert _plain(written) == _plain(expected)


def test_cham_cau_tra_loi():
    brute_force, lookup = CASES[0], CASES[1]
    with_code = {**ANSWER, "optimization_hint": "Sao không viết for x in a: seen.add(x) nhỉ?"}
    results = [check(brute_force, Fake(ANSWER)), check(lookup, Fake(with_code)), check(lookup, Fake("hỏng"))]
    assert [r.right_big_o for r in results] == [True, False, False]
    assert [r.has_code for r in results] == [False, True, False]
    text = report(results)
    assert "Đúng khuôn 2/3, đúng độ phức tạp 1/3, lẫn mã 1/3." in text
    assert "sai khuôn" in text and ANSWER["optimization_hint"] in text
