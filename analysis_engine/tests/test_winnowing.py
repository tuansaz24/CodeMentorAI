import json
import random

import pytest

from analysis_engine.winnowing import Fingerprint, hash_kgrams, select_minima


def fingerprint(text: str, k: int = 3, w: int = 2) -> Fingerprint:
    tokens = text.split()
    return Fingerprint.build(tokens, list(range(1, len(tokens) + 1)), k, w)


def test_vi_du_trong_bai_bao_winnowing():
    """Dãy băm và kết quả chọn lấy nguyên từ Hình 2 của bài báo gốc, với w = 4."""
    hashes = [77, 74, 42, 17, 98, 50, 17, 98, 8, 88, 67, 39, 77, 74, 42, 17, 98]
    assert [hashes[i] for i in select_minima(hashes, 4)] == [17, 17, 8, 39, 17]


def test_bang_nhau_thi_lay_ben_phai():
    assert select_minima([5, 3, 3, 9], 4) == [2]


def test_bai_ngan_hon_mot_cua_so_van_co_dau_van_tay():
    assert len(select_minima([9, 4], 5)) == 1
    assert fingerprint("a b").positions == {}  # ngắn hơn k token thì không có gì để so


def test_doan_chung_du_dai_luon_bi_phat_hien():
    """Tính chất then chốt: chung đoạn dài từ w + k - 1 token thì chung ít nhất một dấu vân tay."""
    rng = random.Random(2026)
    for _ in range(300):
        k, w = rng.randint(2, 6), rng.randint(1, 6)
        common = [rng.choice("abcde") for _ in range(w + k - 1)]
        a = [rng.choice("abcde") for _ in range(rng.randint(0, 20))] + common
        b = common + [rng.choice("abcde") for _ in range(rng.randint(0, 20))]
        chosen = [{h[i] for i in select_minima(h, w)} for h in (hash_kgrams(a, k), hash_kgrams(b, k))]
        assert chosen[0] & chosen[1]


def test_jaccard():
    a, b = fingerprint("a b c d e f"), fingerprint("a b c d e f")
    assert a.jaccard_with(b) == 1.0
    assert a.jaccard_with(fingerprint("u v x y z")) == 0.0
    assert a.jaccard_with(fingerprint("")) == 0.0
    c = fingerprint("a b c d e x y z")
    assert 0 < a.jaccard_with(c) < 1
    assert a.jaccard_with(c) == c.jaccard_with(a)


def test_bai_giong_het_duoc_to_het_moi_dong():
    text = "a b c d e f g a b c d e f g h"
    assert fingerprint(text, k=4, w=4).matched_lines(fingerprint(text, k=4, w=4)) == [(i, i) for i in range(1, 16)]


def test_doan_doi_cho_van_ghep_dung_dong():
    a, b = fingerprint("a b c d e 1 2 3 4 5"), fingerprint("1 2 3 4 5 a b c d e")
    assert a.matched_lines(b) == [(i, i + 5 if i <= 5 else i - 5) for i in range(1, 11)]


def test_doan_lap_lai_o_mot_ben_van_duoc_to_du():
    a, b = fingerprint("a b c d e"), fingerprint("a b c d e x a b c d e")
    assert {line for _, line in a.matched_lines(b)} == {1, 2, 3, 4, 5, 7, 8, 9, 10, 11}
    assert {line for line, _ in b.matched_lines(a)} == {1, 2, 3, 4, 5, 7, 8, 9, 10, 11}


def test_khong_co_gi_chung_thi_khong_to():
    assert fingerprint("a b c d").matched_lines(fingerprint("x y z t")) == []


@pytest.mark.parametrize("tokens", [[], [*"abcdeabc"], ["IF", "ID", "not in", "ID", "is not", "NULL"]])
def test_luu_va_doc_lai_json(tokens):
    original = Fingerprint.build(tokens, list(range(1, len(tokens) + 1)), k=3, w=2)
    assert Fingerprint.from_json(json.loads(json.dumps(original.to_json()))) == original
