"""So cấu trúc AST trên kho đối chiếu 3 tầng (mục 1.5.6, Hình 2.11 và Hình 2.13 của báo cáo)."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from itertools import combinations
from typing import Any, Literal, Protocol

from .languages import FAMILY, GRAMMARS
from .normalizer import Token, normalize
from .winnowing import Fingerprint

Tier = Literal["same_class", "historical", "seed"]

# Tăng số này mỗi khi đổi cách chuẩn hóa, để dấu vân tay đã lưu được tính lại.
NORMALIZER_VERSION = 1


@dataclass(frozen=True)
class Entry:
    """Một bài trong kho đối chiếu của một bài tập."""

    id: Any
    author: Any  # để không so một người với bài cũ của chính họ
    label: str
    language: str
    tier: Tier
    source_code: str
    compiles: bool = True
    stored_fingerprint: dict[str, Any] | None = None


@dataclass(frozen=True)
class Pair:
    a: Entry
    b: Entry
    similarity: float
    matched_lines: list[tuple[int, int]]


@dataclass
class Scan:
    entries: list[Entry] = field(default_factory=list)
    pairs: list[Pair] = field(default_factory=list)  # giống nhiều nhất xếp trước
    skipped: list[tuple[Entry, str]] = field(default_factory=list)  # bài không so được và lý do


class Corpus(Protocol):
    """Nơi cất bài nộp và dấu vân tay. Backend cài đặt bằng PostgreSQL."""

    def entries(self, problem_id: Any) -> Iterable[Entry]: ...

    def save_fingerprint(self, problem_id: Any, entry: Entry, data: dict[str, Any]) -> None: ...


class ASTPlagiarismService:
    parser_map = GRAMMARS

    def __init__(self, corpus: Corpus | None = None, *, k_gram: int = 5, window_w: int = 4, min_tokens: int = 20):
        self.corpus = corpus
        self.k_gram = k_gram
        self.window_w = window_w
        self.min_tokens = min_tokens

    def normalize_ast(self, code: str, lang: str) -> list[Token]:
        return normalize(code, lang)

    def winnowing(self, tokens: Sequence[Token]) -> set[int]:
        return set(self._build(tokens).positions)

    def fingerprint(self, code: str, lang: str) -> Fingerprint:
        return self._build(self.normalize_ast(code, lang))

    def load_fingerprint(self, problem_id: Any, entry: Entry) -> Fingerprint:
        """Dấu vân tay đã lưu từ lần quét trước, hoặc tính mới rồi lưu lại."""
        version = f"{NORMALIZER_VERSION}/{self.k_gram}/{self.window_w}"
        stored = entry.stored_fingerprint
        if stored and stored.get("version") == version:
            return Fingerprint.from_json(stored)
        fingerprint = self.fingerprint(entry.source_code, entry.language)
        self.corpus.save_fingerprint(problem_id, entry, {"version": version, **fingerprint.to_json()})
        return fingerprint

    def scan_3_tiers(self, problem_id: Any) -> Scan:
        """So mọi cặp trong lớp; với khóa trước và mã mẫu thì lấy bài giống nhất của từng sinh viên."""
        scan = Scan()
        fingerprints: dict[Any, Fingerprint] = {}
        for entry in self.corpus.entries(problem_id):
            fingerprint = self.load_fingerprint(problem_id, entry)
            if reason := self._reason_to_skip(entry, fingerprint):
                scan.skipped.append((entry, reason))
            else:
                scan.entries.append(entry)
                fingerprints[entry.id] = fingerprint

        def compare(a: Entry, b: Entry) -> Pair:
            first, second = fingerprints[a.id], fingerprints[b.id]
            return Pair(a, b, first.jaccard_with(second), first.matched_lines(second))

        def most_similar(student: Entry, others: Iterable[Entry]) -> Entry | None:
            mine = fingerprints[student.id]
            return max(others, key=lambda other: mine.jaccard_with(fingerprints[other.id]), default=None)

        students = [entry for entry in scan.entries if entry.tier == "same_class"]
        scan.pairs = [compare(a, b) for a, b in combinations(students, 2) if _comparable(a, b)]
        for tier in ("historical", "seed"):
            references = [entry for entry in scan.entries if entry.tier == tier]
            for student in students:
                if best := most_similar(student, [other for other in references if _comparable(student, other)]):
                    scan.pairs.append(compare(student, best))
        scan.pairs.sort(key=lambda pair: pair.similarity, reverse=True)
        return scan

    def closest(self, problem_id: Any, entry: Entry) -> Pair | None:
        """Bài giống `entry` nhất trong cả ba tầng, hoặc None khi không có bài nào so được."""
        mine = self.load_fingerprint(problem_id, entry)
        if self._reason_to_skip(entry, mine):
            return None
        best: tuple[float, Entry, Fingerprint] | None = None
        for other in self.corpus.entries(problem_id):
            if not _comparable(entry, other):
                continue
            theirs = self.load_fingerprint(problem_id, other)
            similarity = mine.jaccard_with(theirs)
            if not self._reason_to_skip(other, theirs) and (best is None or similarity > best[0]):
                best = (similarity, other, theirs)
        if best is None:
            return None
        similarity, other, theirs = best
        return Pair(entry, other, similarity, mine.matched_lines(theirs))

    def _build(self, tokens: Sequence[Token]) -> Fingerprint:
        return Fingerprint.build([t.kind for t in tokens], [t.line for t in tokens], self.k_gram, self.window_w)

    def _reason_to_skip(self, entry: Entry, fingerprint: Fingerprint) -> str | None:
        if not entry.compiles:
            return "Bài lỗi biên dịch nên không phân tích được đầy đủ."
        if len(fingerprint.tokens) < self.min_tokens:
            return "Bài quá ngắn sau khi bỏ phần khung. Hai bài ngắn dễ giống nhau dù viết độc lập nên không so."
        return None


def _comparable(a: Entry, b: Entry) -> bool:
    return a.author != b.author and FAMILY[a.language] == FAMILY[b.language]
