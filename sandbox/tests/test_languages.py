import pytest

from sandbox.languages import LANGUAGES, java_classes, prepare


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("public class Main { public static void main(String[] a) {} }", ("Main", "Main")),
        ("class TinhTong { public static void main(String[] a) {} }", ("TinhTong", "TinhTong")),
        # Hàm main nằm ở lớp không public: tệp vẫn phải mang tên lớp public.
        (
            "public class SinhVien { int tuoi; }\nclass Chay { static public void main(String... a) {} }",
            ("SinhVien", "Chay"),
        ),
        # Có hai hàm main thì ưu tiên lớp public.
        (
            "class A { public static void main(String[] a) {} }\n"
            "public class B { public static void main(String[] a) {} }",
            ("B", "B"),
        ),
        ("package bai.tap1;\npublic class Main { public static void main(String[] a) {} }", ("Main", "bai.tap1.Main")),
        # Chữ trong chú thích và trong chuỗi không được tính.
        (
            "// public class Sai { public static void main(String[] a) {} }\n"
            '/* class Sai2 { */ public class Dung { String s = "class X {"; char c = \'{\';\n'
            "  public static void main(String[] a) {} }",
            ("Dung", "Dung"),
        ),
        # Lớp lồng bên trong không phải lớp cấp cao nhất.
        (
            "public final class Ngoai { static class Trong { public static void main(String[] a) {} }\n"
            "  public static void main(String[] a) {} }",
            ("Ngoai", "Ngoai"),
        ),
        ("record Diem(int x, int y) {}\ninterface Hinh {}\npublic class Main { }", ("Main", "Main")),
        ("int x = 1;", ("Main", "Main")),
        ("", ("Main", "Main")),
        ("class " + "A" * 5000 + " { public static void main(String[] a) {} }", ("Main", "Main")),
    ],
)
def test_java_file_and_main_class(code: str, expected: tuple[str, str]) -> None:
    assert java_classes(code) == expected


def test_java_heap_follows_problem_limit() -> None:
    program = prepare("public class Bai1 { public static void main(String[] a) {} }", "java")

    assert program.source_name == "Bai1.java"
    assert program.compile_command()[-1] == "Bai1.java"
    assert {"-Xmx65536k", "Bai1"} <= set(program.run_command(memory_kb=65536))


@pytest.mark.parametrize("name", ["c", "cpp", "python"])
def test_other_languages_ignore_class_names(name: str) -> None:
    program = prepare("public class X {}", name)
    assert program.source_name == LANGUAGES[name].source_name
    assert "{" not in "".join(program.compile_command() + program.run_command(65536))
