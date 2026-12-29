"""Nạp các cặp bài đã biết đáp án."""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

LANGUAGE_OF = {".c": "c", ".cpp": "cpp", ".java": "java", ".py": "python"}
OWN_DATA = Path(__file__).parent / "data"
INDEPENDENT = "độc lập"


@dataclass(frozen=True)
class Program:
    problem: str
    name: str
    language: str
    source: str


@dataclass(frozen=True)
class Case:
    a: Program
    b: Program
    level: str  # mức sửa khi chép (L2 tới L6), hoặc INDEPENDENT

    @property
    def copied(self) -> bool:
        return self.level != INDEPENDENT


def _read(path: Path, problem: str, name: str) -> Program:
    return Program(problem, name, LANGUAGE_OF[path.suffix], path.read_text(encoding="utf-8", errors="replace"))


def _cases(original: Program, copies: list[tuple[Program, str]], independent: list[Program]) -> Iterator[Case]:
    for copy, level in copies:
        yield Case(original, copy, level)
    for a, b in combinations([original, *independent], 2):
        yield Case(a, b, INDEPENDENT)


def load_own(root: Path = OWN_DATA) -> list[Case]:
    """Bộ tự viết: mỗi bài tập một bài gốc, năm bản chép sửa tăng dần và năm bài viết độc lập."""
    cases: list[Case] = []
    for folder in sorted(path for path in root.iterdir() if path.is_dir()):
        programs = {path.stem: _read(path, folder.name, path.stem) for path in sorted(folder.iterdir())}
        copies = [(program, name.removeprefix("chep_")) for name, program in programs.items() if name.startswith("chep_")]
        independent = [program for name, program in programs.items() if name.startswith("doc_lap_")]
        cases += _cases(programs["goc"], copies, independent)
    return cases


def load_irplag(root: Path) -> list[Case]:
    """Bộ công khai IR-Plag (Java): mỗi bài tập có ba thư mục original, non-plagiarized và plagiarized/L1 tới L6."""
    cases: list[Case] = []
    for original in sorted(path for path in root.rglob("*") if path.is_dir() and path.name.lower() == "original"):
        folder = original.parent

        def programs(part: Path) -> list[Program]:
            return [_read(path, folder.name, str(path.relative_to(folder))) for path in sorted(part.rglob("*.java"))]

        levels = sorted((folder / "plagiarized").iterdir())
        copies = [(program, level.name) for level in levels for program in programs(level)]
        cases += _cases(programs(original)[0], copies, programs(folder / "non-plagiarized"))
    return cases
