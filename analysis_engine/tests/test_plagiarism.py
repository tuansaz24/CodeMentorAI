import json

import pytest

from analysis_engine.evaluation.dataset import load_own
from analysis_engine.languages import GRAMMARS
from analysis_engine.plagiarism import ASTPlagiarismService, Entry
from analysis_engine.tests.samples import PRIME, SUM_LIST, TINH_TONG
from analysis_engine.winnowing import Fingerprint

RENAMED = PRIME["python"].replace("la_nguyen_to", "check").replace("i ", "uoc ").replace("import sys\n", "# của tôi\n")
OTHER = """\
n = int(input())
dem = 0
for d in range(1, n + 1):
    if n % d == 0:
        dem += 1
if dem == 2:
    print("YES")
else:
    print("NO")
"""


class MemoryCorpus:
    def __init__(self, *entries: Entry):
        self.saved: dict = {}
        self._entries = entries

    def entries(self, problem_id):
        return self._entries

    def save_fingerprint(self, problem_id, entry, data):
        self.saved[entry.id] = data


def entry(id, source, tier="same_class", language="python", author=None, **extra) -> Entry:
    return Entry(id, author or id, id, language, tier, source, **extra)


def scan(*entries: Entry, **options):
    return ASTPlagiarismService(MemoryCorpus(*entries), **options).scan_3_tiers("bai")


def similarities(result) -> dict:
    return {(pair.a.id, pair.b.id): round(pair.similarity, 2) for pair in result.pairs}


def test_vi_du_hinh_1_4_ra_dung_1_00():
    service = ASTPlagiarismService()
    a, b = service.fingerprint(TINH_TONG, "python"), service.fingerprint(SUM_LIST, "python")
    assert a.jaccard_with(b) == 1.0
    assert service.winnowing(service.normalize_ast(TINH_TONG, "python")) == set(b.positions)


def test_bai_doi_ten_giong_het_bai_viet_khac_thi_khac():
    result = scan(entry("goc", PRIME["python"]), entry("chep", RENAMED), entry("khac", OTHER))
    assert similarities(result)["goc", "chep"] == 1.0
    assert similarities(result)["goc", "khac"] < 0.4
    assert result.pairs[0].a.id == "goc" and result.pairs[0].b.id == "chep"
    assert (4, 4) in result.pairs[0].matched_lines


def test_khoa_truoc_va_ma_mau_chi_lay_bai_giong_nhat():
    result = scan(
        entry("sv", PRIME["python"]),
        entry("cu-1", OTHER, "historical"),
        entry("cu-2", RENAMED, "historical"),
        entry("mau", PRIME["python"], "seed"),
    )
    assert similarities(result) == {("sv", "cu-2"): 1.0, ("sv", "mau"): 1.0}
    assert [pair.b.tier for pair in result.pairs] == ["historical", "seed"]


def test_khong_so_bai_cu_cua_chinh_minh():
    result = scan(entry("moi", PRIME["python"], author="an"), entry("cu", PRIME["python"], "historical", author="an"))
    assert result.pairs == []


def test_tim_bai_giong_nhat_trong_ca_ba_tang():
    moi = entry("moi", PRIME["python"], author="an")
    corpus = MemoryCorpus(
        moi,
        entry("bai-cu-cua-minh", PRIME["python"], author="an"),
        entry("loi", PRIME["python"], compiles=False),
        entry("khac", OTHER),
        entry("chep", RENAMED, "historical"),
    )
    pair = ASTPlagiarismService(corpus).closest("bai", moi)
    assert (pair.a.id, pair.b.id, pair.similarity) == ("moi", "chep", 1.0)


def test_khong_co_bai_nao_de_so():
    moi = entry("moi", PRIME["python"])
    assert ASTPlagiarismService(MemoryCorpus(moi)).closest("bai", moi) is None
    ngan = entry("ngan", "print(1)")
    assert ASTPlagiarismService(MemoryCorpus(ngan, moi)).closest("bai", ngan) is None


@pytest.mark.parametrize("language", GRAMMARS)
def test_moi_ngon_ngu_tu_so_voi_chinh_no(language):
    result = scan(entry("a", PRIME[language], language=language), entry("b", PRIME[language], language=language))
    assert similarities(result) == {("a", "b"): 1.0}


def test_chi_so_cung_ngon_ngu_rieng_c_va_cpp_la_mot():
    result = scan(*(entry(language, PRIME[language], language=language) for language in GRAMMARS))
    assert list(similarities(result)) == [("c", "cpp")]
    assert result.pairs[0].similarity > 0.9


def test_bai_qua_ngan_va_bai_loi_bien_dich_duoc_bo_qua_kem_ly_do():
    result = scan(
        entry("ngan", "a, b = map(int, input().split())\nprint(a + b)"),
        entry("loi", PRIME["python"], compiles=False),
        entry("tot", PRIME["python"]),
    )
    assert [e.id for e in result.entries] == ["tot"]
    reasons = {e.id: reason for e, reason in result.skipped}
    assert "quá ngắn" in reasons["ngan"] and "lỗi biên dịch" in reasons["loi"]


def test_dung_lai_dau_van_tay_da_luu_den_khi_doi_tham_so():
    corpus = MemoryCorpus(entry("a", PRIME["python"]), entry("b", OTHER))
    first = ASTPlagiarismService(corpus).scan_3_tiers("bai")
    stored = [entry(e.id, "mã nguồn này không được đọc tới", stored_fingerprint=corpus.saved[e.id]) for e in corpus.entries("")]
    reused = MemoryCorpus(*stored)
    assert similarities(ASTPlagiarismService(reused).scan_3_tiers("bai")) == similarities(first)
    assert reused.saved == {}
    ASTPlagiarismService(reused, k_gram=7).scan_3_tiers("bai")
    assert set(reused.saved) == {"a", "b"}


def test_dau_van_tay_cua_moi_bai_mau_luu_roi_doc_lai_van_nhu_cu():
    """Bài thật có những ký hiệu mà test viết tay dễ bỏ sót, như toán tử "not in" của Python."""
    service = ASTPlagiarismService()
    for program in {program for case in load_own() for program in (case.a, case.b)}:
        original = service.fingerprint(program.source, program.language)
        assert Fingerprint.from_json(json.loads(json.dumps(original.to_json()))) == original, program
