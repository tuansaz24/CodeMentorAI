"""Các phép đo: độ giống của từng cặp, Precision, Recall, F1, AUC và chia chéo theo bài tập."""

import random
import re
from collections import defaultdict
from collections.abc import Callable, Sequence
from dataclasses import dataclass, fields
from functools import cache
from statistics import median
from unittest import mock

from .. import normalizer
from ..normalizer import Token, normalize
from ..plagiarism import ASTPlagiarismService
from ..winnowing import Fingerprint
from .dataset import Case, Program

DEFAULTS = ASTPlagiarismService()
THRESHOLDS = [percent / 100 for percent in range(5, 100)]


@cache
def with_ast(program: Program) -> list[Token]:
    return normalize(program.source, program.language)


@cache
def with_ast_and_boilerplate(program: Program) -> list[Token]:
    with mock.patch.object(normalizer, "strip_boilerplate", return_value=None):
        return normalize(program.source, program.language)


@cache
def raw_words(program: Program) -> list[Token]:
    """Mốc so sánh: giữ nguyên từng từ trong mã nguồn, không qua cây cú pháp."""
    return [Token(word, 0) for word in re.findall(r"\w+|[^\w\s]", program.source)]


def similarities(
    cases: Sequence[Case],
    tokenize: Callable[[Program], list[Token]] = with_ast,
    k: int = DEFAULTS.k_gram,
    w: int = DEFAULTS.window_w,
) -> list[float]:
    @cache
    def fingerprint(program: Program) -> Fingerprint:
        tokens = tokenize(program)
        return Fingerprint.build([token.kind for token in tokens], [token.line for token in tokens], k, w)

    def similarity(case: Case) -> float:
        if min(len(tokenize(case.a)), len(tokenize(case.b))) < DEFAULTS.min_tokens:
            return 0.0  # hệ thống không so bài quá ngắn, nên cặp này không bao giờ bị cảnh báo
        return fingerprint(case.a).jaccard_with(fingerprint(case.b))

    return [similarity(case) for case in cases]


@dataclass(frozen=True)
class Counts:
    """Số cặp bị cảnh báo ở một ngưỡng."""

    hits: int = 0  # cặp chép bị cảnh báo
    false_alarms: int = 0  # cặp độc lập bị cảnh báo
    copies: int = 0
    independents: int = 0

    @classmethod
    def at(cls, threshold: float, scores: Sequence[float], cases: Sequence[Case]) -> "Counts":
        flagged = [case.copied for score, case in zip(scores, cases, strict=True) if score >= threshold]
        copies = sum(case.copied for case in cases)
        return cls(sum(flagged), len(flagged) - sum(flagged), copies, len(cases) - copies)

    def __add__(self, other: "Counts") -> "Counts":
        return Counts(*(getattr(self, field.name) + getattr(other, field.name) for field in fields(self)))

    @property
    def precision(self) -> float:
        flagged = self.hits + self.false_alarms
        return self.hits / flagged if flagged else 1.0

    @property
    def recall(self) -> float:
        return self.hits / self.copies

    @property
    def f1(self) -> float:
        return 2 * self.hits / (self.copies + self.hits + self.false_alarms)

    @property
    def false_alarm_rate(self) -> float:
        return self.false_alarms / self.independents


def area_under_roc(scores: Sequence[float], cases: Sequence[Case]) -> float:
    """Xác suất một cặp chép có điểm cao hơn một cặp độc lập, lấy ngẫu nhiên."""
    copies = [score for score, case in zip(scores, cases, strict=True) if case.copied]
    others = [score for score, case in zip(scores, cases, strict=True) if not case.copied]
    return sum((a > b) + (a == b) / 2 for a in copies for b in others) / (len(copies) * len(others))


def best_threshold(scores: Sequence[float], cases: Sequence[Case]) -> float:
    """Ngưỡng cho F1 cao nhất. Nhiều ngưỡng bằng nhau thì lấy ngưỡng ở giữa."""
    f1 = {threshold: Counts.at(threshold, scores, cases).f1 for threshold in THRESHOLDS}
    highest = max(f1.values())
    return median(threshold for threshold, value in f1.items() if value == highest)


def by_problem(scores: Sequence[float], cases: Sequence[Case]) -> list[tuple[list[float], list[Case]]]:
    groups: dict[str, tuple[list[float], list[Case]]] = defaultdict(lambda: ([], []))
    for score, case in zip(scores, cases, strict=True):
        groups[case.a.problem][0].append(score)
        groups[case.a.problem][1].append(case)
    return list(groups.values())


def cross_validate(scores: Sequence[float], cases: Sequence[Case]) -> Counts:
    """Chọn ngưỡng trên các bài tập khác rồi mới chấm bài tập này, để không tự chấm bài mình đã xem."""
    groups = by_problem(scores, cases)
    total = Counts()
    for held_out in groups:
        seen = [group for group in groups if group is not held_out]
        threshold = best_threshold([score for group in seen for score in group[0]], [case for group in seen for case in group[1]])
        total += Counts.at(threshold, *held_out)
    return total


def confidence_interval(
    measure: Callable[[Counts], float], threshold: float, scores: Sequence[float], cases: Sequence[Case], rounds: int = 2000
) -> tuple[float, float]:
    """Khoảng tin cậy 95%: tính lại trên những bộ bài tập rút ngẫu nhiên có lặp (bootstrap)."""
    counts = [Counts.at(threshold, *group) for group in by_problem(scores, cases)]
    draw = random.Random(0)
    values = sorted(measure(sum(draw.choices(counts, k=len(counts)), Counts())) for _ in range(rounds))
    return values[rounds // 40], values[-1 - rounds // 40]
