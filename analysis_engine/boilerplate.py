"""Bỏ mã khung: phần sinh viên nào cũng viết giống nhau nên không nói lên điều gì về sao chép.

Gồm hàm main, đoạn nhập dữ liệu, câu lệnh in và các vòng lặp chỉ để nhập hoặc in. Giữ chúng lại thì hai
bài ngắn viết hoàn toàn độc lập cũng giống nhau quá nửa.
"""

from collections.abc import Iterable, Iterator

from tree_sitter import Node

from .languages import CALLS, COMMENTS, callee, descendants, function_name, text_of

INPUT_CALLS = frozenset(
    """
    input readline readlines scanf fscanf sscanf gets fgets getline getchar sync_with_stdio freopen
    next nextInt nextLong nextDouble nextFloat nextLine nextToken readLine
    """.split()
)
INPUT_OBJECTS = frozenset("stdin cin Scanner BufferedReader InputStreamReader StringTokenizer".split())
OUTPUT_CALLS = frozenset("print println printf puts putchar write flush".split())
# Hàm chỉ để dàn trang khi in, không phải bước tính toán.
FORMAT_CALLS = OUTPUT_CALLS | frozenset(
    "str repr join map format list tuple int float round to_string setw setprecision valueOf toString".split()
)

NAMES = frozenset("identifier type_identifier".split())
BINARY = frozenset("binary_expression binary_operator".split())
STRINGS = frozenset("string string_literal concatenated_string char_literal character_literal".split())
DECISIONS = frozenset(
    "conditional_expression ternary_expression if_clause boolean_operator comparison_operator not_operator".split()
)
LOOPS = frozenset("for_statement while_statement for_range_loop enhanced_for_statement".split())
BLOCKS = frozenset("block compound_statement".split())
SIMPLE_STATEMENTS = frozenset("expression_statement declaration local_variable_declaration".split())


def strip_boilerplate(node: Node) -> list[Node] | None:
    """Phần còn lại của một nút sau khi bỏ mã khung. None nghĩa là nút này không phải mã khung."""
    if node.type in SIMPLE_STATEMENTS and (_is_input(node) or text_of(node) == "main()"):
        return []
    if node.type in LOOPS and _only_moves_data(node):
        return []
    if node.type == "if_statement" and "__name__" in text_of(node.child_by_field_name("condition")):
        return node.children_by_field_name("consequence")
    printed = _printed_expression(node)
    if printed is not None:
        return list(_computed_parts(printed))
    return _main_body(node)


def _without_comments(nodes: Iterable[Node]) -> list[Node]:
    return [node for node in nodes if node.type not in COMMENTS]


def _is_input(node: Node) -> bool:
    """Câu lệnh đọc dữ liệu vào, hoặc chuẩn bị để đọc như Scanner sc = new Scanner(System.in)."""
    return _printed_expression(node) is None and any(
        callee(item) in INPUT_CALLS if item.type in CALLS else item.type in NAMES and text_of(item) in INPUT_OBJECTS
        for item in descendants(node)
    )


def _only_moves_data(node: Node) -> bool:
    """Vòng lặp mà cả thân chỉ để nhập hoặc in dữ liệu có sẵn."""
    pending = node.children_by_field_name("body")
    while pending:
        item = pending.pop()
        if item.type in BLOCKS:
            pending.extend(_without_comments(item.named_children))
        elif item.type in LOOPS:
            pending.extend(item.children_by_field_name("body"))
        elif item.type not in SIMPLE_STATEMENTS or strip_boilerplate(item) != []:
            return False
    return True


def _printed_expression(node: Node) -> list[Node] | None:
    """Các giá trị được in ra. None nếu nút không phải câu lệnh in."""
    if node.type != "expression_statement" or not node.named_children:
        return None
    expression = node.named_children[0]
    if expression.type in CALLS:
        arguments = expression.child_by_field_name("arguments")
        return arguments.named_children if arguments and callee(expression) in OUTPUT_CALLS else None
    first = expression
    while first and first.type == "binary_expression":  # cout << a << b là ((cout << a) << b)
        first = first.child_by_field_name("left")
    return [expression] if text_of(first).removeprefix("std::") == "cout" else None


def _computed_parts(printed: list[Node]) -> Iterator[Node]:
    """Trong các giá trị được in, chỉ giữ biểu thức có tính toán: print(n) bỏ, print(a + b) giữ a + b."""
    pending = printed[::-1]
    while pending:
        item = pending.pop()
        if item.type == "parenthesized_expression":
            pending += item.named_children[::-1]
        elif operands := _joined_text(item):
            pending += operands
        elif any(_is_computation(part) for part in descendants(item)):
            yield item


def _joined_text(node: Node) -> list[Node]:
    """Các phần của cout << a << b, của "x" + a + "y" hay "%d" % a, xếp từ phải sang trái. Rỗng nếu không phải nối chữ."""
    operands: list[Node] = []
    signs = set()
    while node.type in BINARY and _sign(node) in ("<<", "+", "%"):
        signs.add(_sign(node))
        operands += node.children_by_field_name("right")
        node = node.child_by_field_name("left") or node.children[0]
    operands.append(node)
    return operands if "<<" in signs or signs and any(item.type in STRINGS for item in operands) else []


def _sign(node: Node) -> str:
    return text_of(node.child_by_field_name("operator"))


def _is_computation(node: Node) -> bool:
    if node.type in CALLS:
        return callee(node) not in FORMAT_CALLS
    if node.type in BINARY:
        return _sign(node) != "<<" and not any(child.type in STRINGS for child in node.children)
    return node.type in DECISIONS


def _main_body(node: Node) -> list[Node] | None:
    """Nội dung thật của hàm main, hoặc của lớp Java bao quanh hàm main."""
    body = node.child_by_field_name("body")
    if body is None:
        return None
    if _is_main(node):
        statements = _without_comments(body.named_children)
        return statements[:-1] if statements and statements[-1].type == "return_statement" else statements
    if node.type == "class_declaration" and any(_is_main(member) for member in body.named_children):
        return body.named_children
    return None


def _is_main(node: Node) -> bool:
    return node.type in ("function_definition", "method_declaration") and function_name(node) == "main"
