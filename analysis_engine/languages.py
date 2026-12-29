"""Bộ phân tích cú pháp Tree-sitter cho bốn ngôn ngữ mà hệ thống chấm, và vài hàm đọc cây dùng chung."""

from collections.abc import Iterator
from functools import cache

import tree_sitter_c
import tree_sitter_cpp
import tree_sitter_java
import tree_sitter_python
from tree_sitter import Language, Node, Parser

GRAMMARS = {
    "c": tree_sitter_c,
    "cpp": tree_sitter_cpp,
    "java": tree_sitter_java,
    "python": tree_sitter_python,
}

# C và C++ gần như chung cú pháp nên so được với nhau; các ngôn ngữ khác chỉ so trong cùng ngôn ngữ.
FAMILY = {"c": "c", "cpp": "c", "java": "java", "python": "python"}

COMMENTS = frozenset({"comment", "line_comment", "block_comment"})
CALLS = frozenset({"call", "call_expression", "method_invocation"})
FUNCTIONS = frozenset({"function_definition", "method_declaration", "constructor_declaration"})


@cache
def _parser(language: str) -> Parser:
    return Parser(Language(GRAMMARS[language].language()))


def parse(code: str, language: str) -> Node:
    """Nút gốc của cây cú pháp. Mã có lỗi cú pháp vẫn cho ra cây, phần lỗi nằm trong các nút ERROR."""
    return _parser(language).parse(code.encode()).root_node


def text_of(node: Node | None) -> str:
    return node.text.decode(errors="replace") if node and node.text else ""


def descendants(node: Node) -> Iterator[Node]:
    """Nút này và mọi nút bên trong, theo thứ tự trong mã nguồn."""
    pending = [node]
    while pending:
        current = pending.pop()
        yield current
        pending.extend(reversed(current.children))


def callee(call: Node) -> str:
    """Tên hàm được gọi, bỏ phần đứng trước dấu chấm hoặc dấu ::"""
    name = call.child_by_field_name("name") or call.child_by_field_name("function")
    return text_of(name).rsplit(".", 1)[-1].rsplit("::", 1)[-1]


def function_name(node: Node) -> str:
    """Tên hàm ở nơi định nghĩa. C và C++ giấu tên trong các lớp declarator, như int *f(int n)."""
    name = node.child_by_field_name("name")
    declarator = node.child_by_field_name("declarator")
    while name is None and declarator is not None:
        inner = declarator.child_by_field_name("declarator")
        name = declarator if inner is None else None
        declarator = inner
    return text_of(name).rsplit("::", 1)[-1]


def blank_comments(code: str, language: str) -> str:
    """Thay chú thích và docstring bằng khoảng trắng, giữ nguyên vị trí từng dòng.

    Sinh viên hay ghi họ tên, mã số trong chú thích, nên phải xóa trước khi cho người khác xem bài.
    """
    source = bytearray(code.encode())
    for node in descendants(parse(code, language)):
        is_docstring = node.type == "expression_statement" and [c.type for c in node.children] == ["string"]
        if node.type in COMMENTS or is_docstring:
            hidden = source[node.start_byte : node.end_byte]
            source[node.start_byte : node.end_byte] = bytes(b if b in b"\r\n" else 32 for b in hidden)
    return source.decode()
