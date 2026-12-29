"""Đo Precision, Recall và chọn tham số cho bộ so cấu trúc. In ra bảng Markdown.

    python -m analysis_engine.evaluation
    python -m analysis_engine.evaluation --irplag <thư mục IR-Plag đã giải nén>
"""

import argparse
import sys
from collections.abc import Sequence
from operator import attrgetter
from pathlib import Path
from statistics import median

from .dataset import Case, load_irplag, load_own
from .measure import (
    DEFAULTS,
    Counts,
    area_under_roc,
    best_threshold,
    confidence_interval,
    cross_validate,
    raw_words,
    similarities,
    with_ast,
    with_ast_and_boilerplate,
)

SUGGESTED_THRESHOLD = 0.5


def number(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


def print_table(header: str, rows: Sequence[Sequence[object]]) -> None:
    columns = header.split(" | ")
    print("| " + " | ".join(columns) + " |")
    print("|" + "---|" * len(columns))
    for row in rows:
        print("| " + " | ".join(number(cell) if isinstance(cell, float) else str(cell) for cell in row) + " |")
    print()


def compare_approaches(cases: Sequence[Case]) -> None:
    approaches = {
        "So từng từ trong mã nguồn": raw_words,
        "Cây cú pháp, giữ mã khung": with_ast_and_boilerplate,
        "Cây cú pháp, bỏ mã khung": with_ast,
    }
    rows = []
    for name, tokenize in approaches.items():
        scores = similarities(cases, tokenize)
        checked = cross_validate(scores, cases)
        rows.append([name, area_under_roc(scores, cases), checked.precision, checked.recall, checked.f1])
    print_table("Cách so | AUC | Precision | Recall | F1", rows)


def compare_parameters(cases: Sequence[Case]) -> None:
    rows = []
    for k in (3, 4, 5, 6):
        for w in (2, 3, 4, 5):
            scores = similarities(cases, k=k, w=w)
            checked = cross_validate(scores, cases)
            rows.append([k, w, area_under_roc(scores, cases), best_threshold(scores, cases), checked.precision, checked.recall, checked.f1])
    print_table("k | w | AUC | Ngưỡng tốt nhất | Precision | Recall | F1", rows)


def compare_thresholds(cases: Sequence[Case], scores: Sequence[float]) -> None:
    rows = []
    for percent in range(20, 95, 5):
        counts = Counts.at(percent / 100, scores, cases)
        rows.append([f"{percent}%", counts.precision, counts.recall, counts.f1, counts.false_alarm_rate])
    print_table("Ngưỡng | Precision | Recall | F1 | Tỉ lệ báo nhầm", rows)

    print(f"Ở ngưỡng {SUGGESTED_THRESHOLD:.0%}, khoảng tin cậy 95%:\n")
    counts = Counts.at(SUGGESTED_THRESHOLD, scores, cases)
    for name, measure in {"Precision": "precision", "Recall": "recall", "Tỉ lệ báo nhầm": "false_alarm_rate"}.items():
        low, high = confidence_interval(attrgetter(measure), SUGGESTED_THRESHOLD, scores, cases)
        print(f"- {name}: {number(getattr(counts, measure))} (từ {number(low)} đến {number(high)})")
    print()


def show_levels(cases: Sequence[Case], scores: Sequence[float]) -> None:
    rows = []
    for level in sorted({case.level for case in cases}):
        values = [score for score, case in zip(scores, cases, strict=True) if case.level == level]
        rows.append([level, len(values), min(values), median(values), max(values)])
    print_table("Mức sửa | Số cặp | Thấp nhất | Trung vị | Cao nhất", rows)


def report(name: str, cases: Sequence[Case]) -> None:
    copies = sum(case.copied for case in cases)
    print(f"# {name}: {copies} cặp chép, {len(cases) - copies} cặp độc lập\n")
    print(f"## Cách so, với k = {DEFAULTS.k_gram}, w = {DEFAULTS.window_w}\n")
    compare_approaches(cases)
    print("## Chọn k và w\n")
    compare_parameters(cases)
    scores = similarities(cases)
    print(f"## Chọn ngưỡng, với k = {DEFAULTS.k_gram}, w = {DEFAULTS.window_w}\n")
    compare_thresholds(cases, scores)
    print("## Độ giống theo mức sửa\n")
    show_levels(cases, scores)


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m analysis_engine.evaluation", description=__doc__.splitlines()[0])
    parser.add_argument("--irplag", type=Path, help="thư mục IR-Plag đã giải nén")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    report("Bộ tự viết", load_own())
    if args.irplag:
        report("IR-Plag", load_irplag(args.irplag))


if __name__ == "__main__":
    main()
