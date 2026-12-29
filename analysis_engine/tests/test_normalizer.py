import random
import time

import pytest

from analysis_engine.languages import GRAMMARS
from analysis_engine.normalizer import normalize
from analysis_engine.tests.samples import PRIME, SUM_LIST, TINH_TONG


def kinds(code: str, language: str) -> str:
    return " ".join(token.kind for token in normalize(code, language))


def test_hinh_1_4_cua_bao_cao():
    expected = "FUNC_DEF ID ASSIGN ID NUM LOOP ID ID AUG_ASSIGN + ID ID RETURN ID"
    assert kinds(TINH_TONG, "python") == expected
    assert kinds(SUM_LIST, "python") == expected


# Mỗi dòng là một cách che giấu sao chép: hai bên phải cho ra cùng một chuỗi token.
SAME = [
    ("c", "int s = 0; s = a + b;", "long long tong=0;\n\n/* cộng */ tong = x + y; // xong", "đổi tên, kiểu, chú thích"),
    ("c", "int a = 5, b;", "int a; int b; a = 7;", "tách khai báo và đổi hằng số"),
    ("c", "if (a) { x = 1; } else { x = 2; }", "if (a) x = 1; else x = 2;", "thêm bớt ngoặc nhọn"),
    ("c", "for (int i = 0; i < n; i++) s += i;", "int i = 0; while (i < n) { s += i; i++; }", "for thành while"),
    ("c", "while (n > 0) n /= 10;", "do { n = n / 10; } while (0 < n);", "while thành do while, đảo vế so sánh"),
    ("c", "p = p->next;", "cur = cur->tiep;", "đổi tên trường của danh sách liên kết"),
    ("cpp", "i++;", "i += 1;", "tăng một đơn vị"),
    ("cpp", "bool f() { return false; }", "int g() { return 0; }", "false thành 0"),
    ("cpp", "std::sort(a.begin(), a.end());", "sort(v.begin(), v.end());", "bỏ std::"),
    ("java", "class A { void f() { x = x + 1; } }", "class B { void g() { y++; } }", "x = x + 1 thành y++"),
    ("java", "class A { int f(int n) { return n; } }", "class A { long g(long m) { return (m); } }", "đổi kiểu trả về"),
    ("python", "if a:\n  x = 1\nelif b:\n  x = 2", "if a:\n  x = 1\nelse:\n  if b:\n    x = 2", "elif thành else if"),
    ("python", "for i in range(n):\n  s += i", "i = 0\nwhile i < n:\n  s += i\n  i += 1", "for range thành while"),
    ("python", "for i in range(2, n + 1):\n  s += i", "i = 2\nwhile i < n + 1:\n  s += i\n  i += 1", "range có đầu cuối"),
    ("python", "def f(a, b):\n  return a", "def f(x: int, y=None) -> int:\n  '''Trả về x'''\n  return x", "thêm kiểu, docstring"),
    ("python", "x = a and not b", "x = (a and (not b))", "thêm ngoặc tròn"),
]


@pytest.mark.parametrize("language, original, disguised, _reason", SAME, ids=[case[3] for case in SAME])
def test_cach_viet_tuong_duong_cho_cung_chuoi_token(language, original, disguised, _reason):
    assert kinds(original, language) == kinds(disguised, language) != ""


DIFFERENT = [
    ("c", "s = a + b;", "s = a * b;"),
    ("c", "while (a < b) x = 1;", "while (a <= b) x = 1;"),
    ("c", "if (a) x = 1;", "while (a) x = 1;"),
    ("python", "x = a[i]", "x = f(i)"),
    ("python", "x = [i for i in a]", "x = a"),
]


@pytest.mark.parametrize("language, a, b", DIFFERENT)
def test_khac_thuat_toan_thi_khac_token(language, a, b):
    assert kinds(a, language) != kinds(b, language)


NOTHING_BUT_FRAME = {
    "python": "import sys\nn = int(input())\na = list(map(int, input().split()))\n"
    "for i in range(n):\n    a.append(int(input()))\nfor x in a:\n    print(x, end=' ')\nprint(f'{n}')",
    "c": "#include <stdio.h>\nint main() { int n, a[100]; scanf(\"%d\", &n);"
    " for (int i = 0; i < n; i++) scanf(\"%d\", &a[i]); printf(\"%d\\n\", a[0]); return 0; }",
    "cpp": "#include <iostream>\nusing namespace std;\nint main() { int n; cin >> n; vector<int> a(n);"
    " for (int i = 0; i < n; i++) { cin >> a[i]; } for (int x : a) cout << x << \" \"; cout << endl; return 0; }",
    "java": "import java.util.*;\npublic class Main { public static void main(String[] args) {"
    " Scanner sc = new Scanner(System.in); int n = sc.nextInt(); String s = sc.next();"
    " System.out.println(\"n = \" + n); } }",
}


@pytest.mark.parametrize("language", GRAMMARS)
def test_ma_khung_khong_sinh_token(language):
    assert kinds(NOTHING_BUT_FRAME[language], language) == ""


def test_phan_tinh_toan_trong_cau_lenh_in_duoc_giu():
    assert kinds("print(a + b)", "python") == "+ ID ID"
    assert kinds('print("Tong:", sum(a))', "python") == "FUNC ID"
    assert kinds('int main() { cout << "Tong " << a + b << endl; }', "cpp") == "+ ID ID"
    assert kinds('int main() { printf("%d", f(n)); }', "c") == "FUNC ID"
    java = 'class Main { public static void main(String[] a) { System.out.println("Tong " + (x + y)); } }'
    assert kinds(java, "java") == "+ ID ID"


def test_vong_lap_loc_roi_in_khong_phai_ma_khung():
    assert kinds("for x in a:\n    if x % 2 == 0:\n        print(x)", "python") == "LOOP ID ID IF == % ID NUM NUM"


def test_viet_trong_main_hay_ngoai_main_deu_nhu_nhau():
    inside = "def main():\n    s = 0\n    s += 1\n\nif __name__ == '__main__':\n    main()\n"
    assert kinds(inside, "python") == kinds("s = 0\ns += 1", "python")


def test_c_va_cpp_cho_ket_qua_nhu_nhau():
    code = PRIME["c"]
    assert kinds(code, "c") == kinds(code, "cpp")


def test_so_dong_dung_voi_ma_nguon():
    lines = {token.line: token.kind for token in reversed(normalize(TINH_TONG, "python"))}
    assert lines == {1: "FUNC_DEF", 3: "ASSIGN", 4: "LOOP", 5: "AUG_ASSIGN", 6: "RETURN"}


@pytest.mark.parametrize("language", GRAMMARS)
def test_ma_hong_khong_lam_sap(language):
    """Bài nộp có thể cụt, lỗi cú pháp hay chứa ký tự lạ. Khi đó vẫn phải ra một chuỗi token nào đó."""
    rng = random.Random(7)
    source = PRIME[language] + NOTHING_BUT_FRAME[language]
    for _ in range(400):
        start, end = sorted(rng.sample(range(len(source)), 2))
        noise = "".join(rng.choices("(){}[];:=<>+-*/\"'\n\t ăế\0i", k=rng.randint(0, 6)))
        broken = rng.choice([source[start:end], source[:start] + source[end:], source[:start] + noise + source[start:]])
        normalize(broken, language)
    normalize("", language)


DEEP = {
    "phép cộng 5000 số hạng": ("python", "x = " + "+".join(["a"] * 5000)),
    "nối 5000 chuỗi để in": ("python", "print(" + "+".join(['"a"'] * 5000) + ")"),
    "nối chuỗi nằm trong lời gọi": ("python", "print(str(" + "+".join(['"a"'] * 5000) + "))"),
    "cout 5000 giá trị": ("cpp", "int main() { cout" + " << a" * 5000 + "; }"),
    "3000 dấu ngoặc lồng nhau": ("c", "x = " + "(" * 3000 + "a" + ")" * 3000 + ";"),
    "500 vòng lặp lồng nhau": ("c", "int main() { " + "for (;;) " * 500 + "x = 1; }"),
}


@pytest.mark.parametrize("language, code", DEEP.values(), ids=DEEP)
def test_ma_co_y_viet_rat_sau_van_xu_ly_nhanh(language, code):
    """Không tràn ngăn xếp, và một bài nộp phá hoại cũng không giữ máy chủ quá lâu."""
    started = time.perf_counter()
    normalize(code, language)
    assert time.perf_counter() - started < 3
