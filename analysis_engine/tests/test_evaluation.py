"""Kiểm các phép đo bằng những ví dụ tính tay được."""

from operator import attrgetter

import pytest

from analysis_engine.evaluation.dataset import INDEPENDENT, Case, Program, load_irplag, load_own
from analysis_engine.evaluation.measure import (
    Counts,
    area_under_roc,
    best_threshold,
    confidence_interval,
    cross_validate,
    raw_words,
    similarities,
    with_ast_and_boilerplate,
)


def cases(problem: str) -> list[Case]:
    """Hai cặp chép rồi hai cặp độc lập."""
    program = Program(problem, "x", "python", "")
    return [Case(program, program, level) for level in ("L2", "L2", INDEPENDENT, INDEPENDENT)]


def test_counts_at_a_threshold():
    counts = Counts.at(0.5, [0.9, 0.4, 0.5, 0.1], cases("a"))
    assert counts == Counts(hits=1, false_alarms=1, copies=2, independents=2)
    assert (counts.precision, counts.recall, counts.f1, counts.false_alarm_rate) == (0.5, 0.5, 0.5, 0.5)


def test_no_alarm_is_never_wrong_but_misses_everything():
    counts = Counts.at(0.95, [0.9, 0.4, 0.5, 0.1], cases("a"))
    assert (counts.precision, counts.recall, counts.f1) == (1, 0, 0)


def test_area_under_roc_counts_correctly_ordered_pairs():
    assert area_under_roc([0.9, 0.4, 0.5, 0.1], cases("a")) == 0.75
    assert area_under_roc([0.3, 0.3, 0.3, 0.3], cases("a")) == 0.5


def test_best_threshold_sits_in_the_middle_of_the_gap():
    assert best_threshold([0.8, 0.8, 0.2, 0.2], cases("a")) == pytest.approx(0.505)


def test_cross_validation_does_not_look_at_the_problem_being_scored():
    # Bài b chép mà chỉ giống 40%. Ngưỡng chọn từ bài a là khoảng 50% nên bỏ sót cả hai cặp chép của b.
    scores = [0.8, 0.8, 0.2, 0.2, 0.4, 0.4, 0.1, 0.1]
    assert cross_validate(scores, cases("a") + cases("b")) == Counts(hits=2, false_alarms=0, copies=4, independents=4)


def test_confidence_interval_is_wide_when_problems_disagree():
    scores = [0.8, 0.8, 0.2, 0.2, 0.4, 0.4, 0.1, 0.1]
    both = cases("a") + cases("b")
    assert confidence_interval(attrgetter("recall"), 0.5, scores, both) == (0, 1)
    assert confidence_interval(attrgetter("false_alarm_rate"), 0.5, scores, both) == (0, 0)


def test_own_dataset():
    own = load_own()
    assert sum(case.copied for case in own) == 40
    assert sum(not case.copied for case in own) == 120
    assert all(case.a.problem == case.b.problem and case.a.language == case.b.language for case in own)


def test_renaming_never_hides_a_copy():
    renamed = [case for case in load_own() if case.level == "L2"]
    assert similarities(renamed) == [1.0] * 8


def test_syntax_tree_without_boilerplate_beats_comparing_words():
    own = load_own()
    words, with_boilerplate, final = (
        area_under_roc(similarities(own, *tokenizer), own) for tokenizer in ([raw_words], [with_ast_and_boilerplate], [])
    )
    assert words < with_boilerplate < final
    assert final > 0.95


def test_reads_the_ir_plag_layout(tmp_path):
    for path in ("Original/T1.java", "non-plagiarized/01/A.java", "non-plagiarized/02/B.java", "plagiarized/L1/01/C.java", "plagiarized/L6/01/D.java"):
        file = tmp_path / "IR-Plag-Dataset" / "case-01" / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("class T {}", encoding="utf-8")
    loaded = load_irplag(tmp_path)
    assert [case.level for case in loaded if case.copied] == ["L1", "L6"]
    assert sum(not case.copied for case in loaded) == 3  # bài gốc và hai bài độc lập, từng đôi một
