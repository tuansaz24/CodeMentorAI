"""Đặc trưng cấu trúc của một bài nộp, dùng để neo nhận xét của LLM vào mã thật (mục 1.6.3)."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from hashlib import blake2b

from tree_sitter import Node

from .languages import CALLS, COMMENTS, FUNCTIONS, callee, descendants, function_name, parse, text_of

LOOPS = frozenset("for_statement while_statement do_statement for_range_loop enhanced_for_statement for_in_clause".split())
COMPREHENSIONS = frozenset(
    "list_comprehension set_comprehension dictionary_comprehension generator_expression".split()
)
TOP_LEVEL = ""  # mã viết ngoài mọi hàm


@dataclass
class _Function:
    loop_depth: int = 0
    calls: dict[str, int] = field(default_factory=dict)  # hàm được gọi -> lời gọi nằm trong mấy tầng vòng lặp


@dataclass(frozen=True)
class Structure:
    functions: int
    max_loop_depth: int  # tính cả trường hợp vòng lặp gọi một hàm có vòng lặp
    recursive_functions: int
    library_calls: tuple[str, ...]

    def describe(self) -> str:
        """Mấy dòng tiếng Việt để đưa vào prompt."""
        loops = f"lồng nhau tối đa {self.max_loop_depth} tầng" if self.max_loop_depth else "không có"
        return "\n".join(
            [
                f"- Số hàm tự viết: {self.functions}",
                f"- Vòng lặp: {loops}",
                f"- Đệ quy: {f'có {self.recursive_functions} hàm' if self.recursive_functions else 'không có'}",
                f"- Hàm thư viện được gọi: {', '.join(self.library_calls) or 'không có'}",
            ]
        )


def summarize(code: str, language: str) -> Structure:
    table: dict[str, _Function] = {TOP_LEVEL: _Function()}
    pending = [(parse(code, language), TOP_LEVEL, 0)]
    while pending:
        node, owner, depth = pending.pop()
        if node.type in FUNCTIONS:
            owner, depth = function_name(node), 0
            table.setdefault(owner, _Function())
        elif node.type in LOOPS or node.type in COMPREHENSIONS:
            # [f(x) for x in a] có for_in_clause nằm sau f(x), nên tính tầng lặp ngay từ nút bao ngoài.
            depth += node.type != "for_in_clause"
            table[owner].loop_depth = max(table[owner].loop_depth, depth)
        elif node.type in CALLS:
            calls = table[owner].calls
            calls[callee(node)] = max(calls.get(callee(node), 0), depth)
        pending.extend((child, owner, depth) for child in node.children)

    names = set(table) - {TOP_LEVEL}
    reachable = {name: _reachable(name, table) for name in table}
    return Structure(
        functions=len(names - {"main"}),
        max_loop_depth=max(_loop_depths(table, reachable).values()),
        recursive_functions=sum(name in reachable[name] for name in names),
        library_calls=tuple(sorted(set().union(*(function.calls for function in table.values())) - names - {""})),
    )


def _reachable(name: str, table: dict[str, _Function]) -> set[str]:
    """Các hàm tự viết mà hàm này gọi tới, trực tiếp hoặc qua hàm khác. Có chính nó nghĩa là đệ quy."""
    pending, seen = [name], set[str]()
    while pending:
        found = {other for other in table[pending.pop()].calls if other in table} - seen
        seen |= found
        pending += found
    return seen


def _loop_depths(table: dict[str, _Function], reachable: dict[str, set[str]]) -> dict[str, int]:
    """Số tầng lặp thật sự của từng hàm: vòng lặp của nó cộng vòng lặp nằm trong các hàm nó gọi."""
    depths = {name: function.loop_depth for name, function in table.items()}
    changed = True
    while changed:
        changed = False
        for name, function in table.items():
            for other, depth in function.calls.items():
                # Lời gọi đệ quy không cộng thêm tầng, nếu không sẽ cộng mãi.
                if other in table and name not in reachable[other] and depth + depths[other] > depths[name]:
                    depths[name] = depth + depths[other]
                    changed = True
    return depths


# Nơi một tên được khai báo: loại nút -> các trường chứa tên.
DECLARATIONS = {
    "function_definition": ("name", "declarator", "parameters"),
    "method_declaration": ("name",),
    "constructor_declaration": ("name",),
    "class_definition": ("name",),
    "class_declaration": ("name",),
    "assignment": ("left",),
    "named_expression": ("name",),
    "for_statement": ("left",),
    "for_in_clause": ("left",),
    "for_range_loop": ("declarator",),
    "enhanced_for_statement": ("name",),
    "lambda": ("parameters",),
    "lambda_expression": ("parameters",),
    "declaration": ("declarator",),
    "init_declarator": ("declarator",),
    "variable_declarator": ("name",),
    "parameter_declaration": ("declarator",),
    "formal_parameter": ("name",),
}


def ast_hash(code: str, language: str) -> str:
    """Băm cấu trúc chương trình, dùng làm khóa bộ nhớ đệm nhận xét của LLM.

    Hai bài chỉ khác chú thích, cách trình bày và tên tự đặt thì cùng băm. Khác một hằng số, một phép so sánh
    hay một hàm thư viện là khác băm, vì khi đó lỗi của hai bài có thể khác nhau.
    """
    root = parse(code, language)
    declared = set(_declared_names(root))
    aliases: dict[str, str] = {}
    digest = blake2b(digest_size=16)
    pending: list[Node | str] = [root]
    while pending:
        item = pending.pop()
        if isinstance(item, Node):
            if item.type in COMMENTS:
                continue
            if item.children:
                pending += [")", *reversed(item.children)]
                item = "("  # dấu ngoặc giữ lại hình dạng cây, vì thụt lề của Python không nằm trong nút lá
            else:
                item = text_of(item)
                if item in declared:
                    item = aliases.setdefault(item, f"tên {len(aliases)}")
        digest.update(item.encode() + b"\0")
    return digest.hexdigest()


def _declared_names(root: Node) -> Iterator[str]:
    for node in descendants(root):
        for name in DECLARATIONS.get(node.type, ()):
            for target in node.children_by_field_name(name):
                yield from (text_of(item) for item in descendants(target) if item.type == "identifier")
