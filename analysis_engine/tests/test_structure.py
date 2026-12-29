import time

import pytest

from analysis_engine.languages import GRAMMARS, blank_comments
from analysis_engine.structure import ast_hash, summarize
from analysis_engine.tests.samples import PRIME, SUM_LIST, TINH_TONG


@pytest.mark.parametrize("language", GRAMMARS)
def test_tom_tat_cau_truc(language):
    result = summarize(PRIME[language], language)
    assert (result.functions, result.max_loop_depth, result.recursive_functions) == (1, 1, 0)


def test_do_sau_vong_lap_tinh_ca_ham_duoc_goi():
    code = "def f(a):\n    for x in a:\n        g(x)\n\ndef g(x):\n    while x:\n        for y in x:\n            x -= 1\n"
    assert summarize(code, "python").max_loop_depth == 3


def test_comprehension_cung_la_vong_lap():
    assert summarize("a = [[f(i) for i in r] for r in m]", "python").max_loop_depth == 2
    assert summarize("def f(a):\n    return sum(a)\nb = [f(x) for x in a]", "python").max_loop_depth == 1


def test_de_quy_truc_tiep_va_vong_qua_ham_khac():
    assert summarize("def f(n):\n    return n * f(n - 1)", "python").recursive_functions == 1
    code = "int chan(int n) { return n == 0 || le(n - 1); } int le(int n) { return n != 0 && chan(n - 1); }"
    assert summarize(code, "c").recursive_functions == 2
    assert summarize("int *f(int n) { return g(n); }", "c").recursive_functions == 0


def test_duyet_do_thi_quay_lui_chi_tinh_mot_tang():
    code = "def dfs(u):\n    for v in ke[u]:\n        dfs(v)\n\nfor u in range(n):\n    dfs(u)"
    result = summarize(code, "python")
    assert (result.max_loop_depth, result.recursive_functions) == (2, 1)


def test_rat_nhieu_ham_goi_nhau_van_nhanh():
    """Mỗi hàm gọi mọi hàm sau nó: nếu đi theo từng đường thì có tới 2^58 đường."""
    code = "\n".join(f"def f{i}():\n    " + "; ".join([f"f{j}()" for j in range(i + 1, 60)] or ["pass"]) for i in range(60))
    started = time.perf_counter()
    assert summarize(code, "python").functions == 60
    assert time.perf_counter() - started < 3


def test_ham_thu_vien_khong_gom_ham_tu_viet():
    code = "def f(a):\n    return sorted(a)\nprint(f(list(b)))"
    assert summarize(code, "python").library_calls == ("list", "print", "sorted")
    assert "sorted" in summarize(code, "python").describe()


def test_bam_ast_bo_qua_ten_chu_thich_va_trinh_bay():
    assert ast_hash(TINH_TONG, "python") == ast_hash(SUM_LIST, "python")
    a = "int main() { int tong = 0; for (int i = 0; i < 5; i++) tong += i; }"
    b = "int main()\n{\n  int s=0; // tổng\n  for(int k=0;k<5;k++) s+=k;\n}"
    assert ast_hash(a, "cpp") == ast_hash(b, "cpp")


@pytest.mark.parametrize(
    "a, b",
    [
        ("x = max(a)", "x = min(a)"),  # khác hàm thư viện
        ("x = a[0]", "x = a[1]"),  # khác hằng số
        ("x = a < b", "x = a <= b"),
        ("x = 1\ny = x", "x = 1\ny = y"),  # cùng dạng nhưng dùng nhầm biến
        ("if a:\n    x = 1\ny = 2", "if a:\n    x = 1\n    y = 2"),  # chỉ khác thụt lề
    ],
)
def test_bam_ast_phan_biet_khac_biet_co_the_gay_loi(a, b):
    assert ast_hash(a, "python") != ast_hash(b, "python")


def test_xoa_chu_thich_giu_nguyen_so_dong():
    code = '"""Nguyễn Văn A - K19"""\n# MSV 123\nx = 1  # của tôi\nprint("#không phải chú thích")\n'
    hidden = blank_comments(code, "python")
    assert "Nguyễn" not in hidden and "123" not in hidden and "của tôi" not in hidden
    assert hidden.splitlines()[2].rstrip() == "x = 1"
    assert hidden.splitlines()[3] == 'print("#không phải chú thích")'
    java = "/* Nguyễn Văn A\n   K19 */\nclass A { } // hết\n"
    assert blank_comments(java, "java").splitlines()[2].rstrip() == "class A { }"
    assert blank_comments(java, "java").count("\n") == java.count("\n")
