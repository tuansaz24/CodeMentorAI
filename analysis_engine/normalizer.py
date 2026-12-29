"""Chuẩn hóa mã nguồn thành chuỗi token cấu trúc (mục 1.5.3 của báo cáo).

Mỗi nút của cây cú pháp được khai triển thành một dãy gồm token và các nút con cần duyệt tiếp. Hai bài
viết cùng một ý bằng hai cách phải cho ra cùng dãy token, nên:

- chú thích, khoảng trắng, dấu ngoặc, kiểu dữ liệu, khai báo rỗng không sinh token;
- tên biến thành ID, lời gọi hàm thành FUNC, hằng số thành NUM hoặc STR;
- các cách viết tương đương quy về một dạng: for/while/do thành LOOP, i++ thành i += 1,
  a > b thành b < a, else if thành if;
- đoạn khung giống nhau ở mọi bài (import, hàm main, nhập và in dữ liệu) bị bỏ.
"""

from collections.abc import Iterator
from dataclasses import dataclass

from tree_sitter import Node

from .boilerplate import strip_boilerplate
from .languages import COMMENTS, parse, text_of


@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    line: int


# Nút không mang thông tin về thuật toán: bỏ cả nút lẫn mọi thứ bên trong.
IGNORED = COMMENTS | frozenset(
    """
    import_statement import_from_statement future_import_statement import_declaration package_declaration
    preproc_include preproc_def preproc_call preproc_function_def using_declaration alias_declaration type_definition
    type type_identifier primitive_type sized_type_specifier template_type type_descriptor placeholder_type_specifier
    integral_type floating_point_type boolean_type void_type generic_type array_type scoped_type_identifier dimensions
    modifiers type_parameters type_arguments template_parameter_list template_argument_list type_qualifier
    storage_class_specifier access_specifier base_class_clause superclass super_interfaces throws
    pass_statement global_statement nonlocal_statement decorator
    """.split()
)

# Nút sinh một token rồi duyệt tiếp các nút con theo thứ tự trong mã nguồn.
STRUCTURE = {
    node_type: kind
    for kind, node_types in {
        "FUNC_DEF": "method_declaration constructor_declaration",
        "LAMBDA": "lambda lambda_expression",
        "CLASS": "class_definition class_declaration class_specifier struct_specifier interface_declaration "
        "enum_declaration enum_specifier record_declaration union_specifier",
        "IF": "if_statement elif_clause if_clause",
        "COND": "conditional_expression ternary_expression",
        "LOOP": "while_statement for_statement for_range_loop enhanced_for_statement for_in_clause",
        "SWITCH": "switch_statement switch_expression match_statement",
        "CASE": "case_statement case_clause switch_block_statement_group switch_rule",
        "RETURN": "return_statement",
        "BREAK": "break_statement",
        "CONTINUE": "continue_statement",
        "GOTO": "goto_statement",
        "YIELD": "yield yield_statement",
        "THROW": "raise_statement throw_statement",
        "TRY": "try_statement try_with_resources_statement",
        "CATCH": "except_clause catch_clause",
        "FINALLY": "finally_clause",
        "WITH": "with_statement",
        "ASSERT": "assert_statement",
        "NEW": "object_creation_expression new_expression array_creation_expression",
        "DELETE": "delete_statement delete_expression",
        "INDEX": "subscript subscript_expression array_access",
        "SLICE": "slice",
        "LIST": "list initializer_list array_initializer",
        "DICT": "dictionary",
        "SET": "set",
        "TUPLE": "tuple",
        "COMP": "list_comprehension set_comprehension dictionary_comprehension generator_expression",
    }.items()
    for node_type in node_types.split()
}

LEAVES = {
    node_type: kind
    for kind, node_types in {
        "ID": "identifier this super qualified_identifier scoped_identifier",
        "NUM": "integer float number_literal decimal_integer_literal hex_integer_literal octal_integer_literal "
        "binary_integer_literal decimal_floating_point_literal hex_floating_point_literal "
        "true false",  # C hay viết return 0 thay cho return false
        "STR": "string string_literal raw_string_literal concatenated_string char_literal character_literal",
        "NULL": "none null null_literal nullptr",
    }.items()
    for node_type in node_types.split()
}

OPERATORS = {"and": "&&", "or": "||", "not": "!", "is": "==", "is not": "!=", "<>": "!=", "//": "/"}
MIRRORED = {">": "<", ">=": "<="}


def normalize(code: str, language: str) -> list[Token]:
    """Chuỗi token cấu trúc của một bài nộp, theo thứ tự trong chương trình."""
    tokens: list[Token] = []
    # Ngăn xếp thay cho đệ quy: biểu thức lồng hàng nghìn tầng cũng không làm tràn bộ nhớ gọi hàm.
    pending: list[Node | Token] = [parse(code, language)]
    while pending:
        item = pending.pop()
        if isinstance(item, Token):
            tokens.append(item)
        else:
            pending.extend(reversed(list(_expand(item))))
    return tokens


def _expand(node: Node) -> Iterator[Node | Token]:
    """Các token và nút con thay thế cho một nút."""
    kind = node.type
    if kind in IGNORED:
        return
    remainder = strip_boilerplate(node)
    if remainder is not None:
        yield from remainder
    elif kind in SPECIAL:
        yield from SPECIAL[kind](node)
    elif kind in LEAVES:
        yield _token(LEAVES[kind], node)
    else:
        if kind in STRUCTURE:
            yield _token(STRUCTURE[kind], node)
        yield from node.named_children


def _token(kind: str, node: Node) -> Token:
    return Token(kind, node.start_point.row + 1)


def _fields(node: Node, *names: str) -> Iterator[Node]:
    for name in names:
        yield from node.children_by_field_name(name)


def _function(node: Node) -> Iterator[Node | Token]:
    yield _token("FUNC_DEF", node)
    declarator = node.child_by_field_name("declarator")  # chỉ có ở C và C++
    while declarator and not declarator.child_by_field_name("parameters"):
        declarator = declarator.child_by_field_name("declarator")
    yield from _fields(declarator or node, "parameters")
    yield from _fields(node, "body")


def _parameter(node: Node) -> Iterator[Token]:
    """Tham số chỉ còn tên; bỏ kiểu và giá trị mặc định."""
    yield _token("ID", node)


def _member(node: Node) -> Iterator[Node]:
    """a.b và p->b: tên trường do người viết đặt nên chỉ giữ phần đứng trước."""
    yield from _fields(node, "object", "argument")


def _call(node: Node) -> Iterator[Node | Token]:
    """Đối tượng gọi hàm tính như tham số đầu tiên: a.push(x) giống push(a, x)."""
    yield _token("FUNC", node)
    function = node.child_by_field_name("function")
    if function is None:
        yield from _fields(node, "object")  # Java
    elif function.type in ("attribute", "field_expression"):
        yield from _member(function)
    yield from _fields(node, "arguments")


def _operator(node: Node) -> Iterator[Node | Token]:
    operands = [child for child in node.named_children if child.type not in COMMENTS]
    for sign in (text_of(child) for child in node.children if not child.is_named):
        sign = OPERATORS.get(sign, sign)
        if sign in MIRRORED and len(operands) == 2:
            sign = MIRRORED[sign]
            operands.reverse()
        yield _token(sign, node)
    yield from operands


def _update(node: Node, sign: str, target: Node, amount: Node | Token) -> Iterator[Node | Token]:
    yield _token("AUG_ASSIGN", node)
    yield _token(OPERATORS.get(sign, sign), node)
    yield target
    yield amount


def _step(node: Node) -> Iterator[Node | Token]:
    """i++, ++i, i-- giống i += 1, i -= 1"""
    for target in node.named_children[:1]:
        sign = "+" if any(child.type == "++" for child in node.children) else "-"
        yield from _update(node, sign, target, _token("NUM", node))


def _assignment(node: Node) -> Iterator[Node | Token]:
    target = node.child_by_field_name("left") or node.child_by_field_name("name") or node.child_by_field_name("declarator")
    value = node.child_by_field_name("right") or node.child_by_field_name("value")
    if target is None or value is None:
        return  # chỉ khai báo, chưa gán gì
    operator = node.child_by_field_name("operator")
    sign = text_of(operator).removesuffix("=") if operator else ""
    if sign:
        yield from _update(node, sign, target, value)
        return
    left, right = value.child_by_field_name("left"), value.child_by_field_name("right")
    if left and right and value.type in ("binary_expression", "binary_operator") and text_of(left) == text_of(target):
        yield from _update(node, text_of(value.child_by_field_name("operator")), target, right)  # x = x + y
        return
    yield _token("ASSIGN", node)
    yield target
    yield value


def _declaration(node: Node) -> Iterator[Node]:
    """int a, b = 5; chỉ giữ phần có gán giá trị, nên int b; b = 5; cũng cho kết quả như vậy."""
    yield from (child for child in node.named_children if child.type in ("init_declarator", "variable_declarator"))


def _counting_loop(node: Node) -> Iterator[Node | Token]:
    """for (khởi tạo; điều kiện; bước) thân giống như: khởi tạo; while (điều kiện) { thân; bước }"""
    yield from _fields(node, "initializer", "init")
    yield _token("LOOP", node)
    yield from _fields(node, "condition", "body", "update")


def _do_loop(node: Node) -> Iterator[Node | Token]:
    """do { thân } while (điều kiện) giống như while."""
    yield _token("LOOP", node)
    yield from _fields(node, "condition", "body")


def _range_limits(source: Node, number: Token) -> list[Node | Token]:
    """Giá trị đầu, cuối và bước nhảy của range(...). Rỗng nếu biểu thức không phải range."""
    if source.type != "call" or text_of(source.child_by_field_name("function")) != "range":
        return []
    limits = [child for child in source.child_by_field_name("arguments").named_children if child.type not in COMMENTS]
    return {1: [number, *limits, number], 2: [*limits, number], 3: limits}.get(len(limits), [])


def _for(node: Node) -> Iterator[Node | Token]:
    counter, source = node.child_by_field_name("left"), node.child_by_field_name("right")
    if counter is None or source is None:
        yield from _counting_loop(node)
    elif limits := _range_limits(source, _token("NUM", node)):
        start, stop, step = limits
        yield from (_token("ASSIGN", node), counter, start, _token("LOOP", node), _token("<", node), counter, stop)
        yield from _fields(node, "body")
        yield from _update(node, "+", counter, step)
    else:
        yield _token("LOOP", node)
        yield from (counter, source, *_fields(node, "body", "alternative"))


def _string(node: Node) -> Iterator[Node | Token]:
    """Chuỗi của Python; f-string giữ thêm các biểu thức nằm trong {...}."""
    yield _token("STR", node)
    yield from (child for child in node.named_children if child.type == "interpolation")


def _statement(node: Node) -> Iterator[Node]:
    """Câu lệnh chỉ có một chuỗi là docstring, coi như chú thích."""
    yield from (child for child in node.named_children if child.type not in ("string", "concatenated_string"))


SPECIAL = {
    "function_definition": _function,
    "parameter_declaration": _parameter,
    "optional_parameter_declaration": _parameter,
    "formal_parameter": _parameter,
    "spread_parameter": _parameter,
    "typed_parameter": _parameter,
    "default_parameter": _parameter,
    "typed_default_parameter": _parameter,
    "attribute": _member,
    "field_access": _member,
    "field_expression": _member,
    "call": _call,
    "call_expression": _call,
    "method_invocation": _call,
    "binary_operator": _operator,
    "binary_expression": _operator,
    "boolean_operator": _operator,
    "comparison_operator": _operator,
    "unary_operator": _operator,
    "unary_expression": _operator,
    "not_operator": _operator,
    "update_expression": _step,
    "assignment": _assignment,
    "augmented_assignment": _assignment,
    "assignment_expression": _assignment,
    "init_declarator": _assignment,
    "variable_declarator": _assignment,
    "named_expression": _assignment,
    "declaration": _declaration,
    "field_declaration": _declaration,
    "local_variable_declaration": _declaration,
    "for_statement": _for,
    "do_statement": _do_loop,
    "string": _string,
    "expression_statement": _statement,
}
