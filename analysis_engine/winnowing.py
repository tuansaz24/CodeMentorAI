"""Dấu vân tay Winnowing và độ tương đồng Jaccard (mục 1.5.4 và 1.5.5 của báo cáo).

Thuật toán theo Schleimer, Wilkerson & Aiken (2003): băm mọi đoạn k token liên tiếp, rồi trong mỗi
cửa sổ w băm chỉ giữ giá trị nhỏ nhất. Hai bài có chung một đoạn dài từ w + k - 1 token trở lên thì
chắc chắn có chung ít nhất một dấu vân tay.
"""

from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from hashlib import blake2b
from typing import Any

HASH_BYTES = 6  # 48 bit: đủ hiếm trùng ngẫu nhiên, và đọc được chính xác bằng số của JavaScript


def hash_kgrams(tokens: Sequence[str], k: int) -> list[int]:
    """Băm mọi đoạn k token liên tiếp. Phần tử thứ i là băm của tokens[i : i + k]."""
    return [
        int.from_bytes(blake2b("\0".join(tokens[i : i + k]).encode(), digest_size=HASH_BYTES).digest(), "big")
        for i in range(len(tokens) - k + 1)
    ]


def select_minima(hashes: Sequence[int], w: int) -> list[int]:
    """Vị trí các băm được chọn: nhỏ nhất trong từng cửa sổ, bằng nhau thì lấy cái ngoài cùng bên phải."""
    if not hashes:
        return []
    chosen: list[int] = []
    for start in range(max(len(hashes) - w + 1, 1)):
        window = range(start, min(start + w, len(hashes)))
        position = min(window, key=lambda i: (hashes[i], -i))
        if not chosen or chosen[-1] != position:
            chosen.append(position)
    return chosen


@dataclass(frozen=True)
class Fingerprint:
    """Dấu vân tay của một bài, kèm đủ thông tin để chỉ ra dòng nào trùng dòng nào."""

    k: int
    tokens: list[str]
    lines: list[int]  # lines[i] là số dòng (từ 1) của tokens[i]
    positions: dict[int, list[int]]  # băm đã chọn -> các vị trí bắt đầu của đoạn k token đó

    @classmethod
    def build(cls, tokens: list[str], lines: list[int], k: int, w: int) -> "Fingerprint":
        hashes = hash_kgrams(tokens, k)
        positions: dict[int, list[int]] = {}
        for i in select_minima(hashes, w):
            positions.setdefault(hashes[i], []).append(i)
        return cls(k, tokens, lines, positions)

    def jaccard_with(self, other: "Fingerprint") -> float:
        """J(A, B) = |F(A) ∩ F(B)| / |F(A) ∪ F(B)|, công thức 1.1. Bài không có dấu vân tay thì bằng 0."""
        shared = len(self.positions.keys() & other.positions.keys())
        total = len(self.positions) + len(other.positions) - shared
        return shared / total if total else 0.0

    def matched_lines(self, other: "Fingerprint") -> list[tuple[int, int]]:
        """Các cặp (dòng của bài này, dòng của bài kia) thuộc những đoạn trùng nhau."""
        pairs = {(self.lines[i], other.lines[j]) for i, j in _aligned_tokens(self, other)}
        # Đoạn lặp lại nhiều lần ở bài kia nhưng chỉ có một lần ở bài này vẫn phải được tô đủ.
        pairs |= {(self.lines[i], other.lines[j]) for j, i in _aligned_tokens(other, self)}
        return sorted(pairs)

    def to_json(self) -> dict[str, Any]:
        return {
            "k": self.k,
            "tokens": " ".join(self.tokens),
            "lines": self.lines,
            "hashes": {str(value): positions for value, positions in self.positions.items()},
        }

    @classmethod
    def from_json(cls, data: dict[str, Any]) -> "Fingerprint":
        positions = {int(value): list(found) for value, found in data["hashes"].items()}
        return cls(data["k"], data["tokens"].split(), list(data["lines"]), positions)


def _aligned_tokens(a: Fingerprint, b: Fingerprint) -> Iterator[tuple[int, int]]:
    """Ghép từng token của a với token tương ứng ở b, chỉ trong các đoạn có chung dấu vân tay."""
    starts = sorted((i, value) for value in a.positions.keys() & b.positions.keys() for i in a.positions[value])
    covered = 0  # các token của a trước vị trí này đã được ghép
    shift = 0  # b lệch so với a bao nhiêu token ở đoạn vừa ghép
    for start, value in starts:
        if start < covered:
            continue
        # Đoạn này có thể xuất hiện nhiều lần ở b: chọn chỗ nối tiếp tự nhiên nhất với đoạn trước.
        shift = min((j - start for j in b.positions[value]), key=lambda s: (abs(s - shift), s))
        i = start
        while i > covered and i + shift > 0 and a.tokens[i - 1] == b.tokens[i - 1 + shift]:
            i -= 1
        while i < len(a.tokens) and i + shift < len(b.tokens) and (
            i < start + a.k or a.tokens[i] == b.tokens[i + shift]
        ):
            yield i, i + shift
            i += 1
        covered = i
