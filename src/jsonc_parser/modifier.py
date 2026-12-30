"""Apply edits to a JSONC document with formatting-aware output."""

from __future__ import annotations

from dataclasses import dataclass

from .cst import ArrayNode, Node, ObjectNode, PropertyNode
from .parser import ParseOptions, _Parser, parse_tree
from .printer import FormatOptions, _print_document, format_node
from .scanner import ScanError


@dataclass(frozen=True)
class Edit:
    """A replacement of `text` for the range [offset, offset + length)."""

    offset: int
    length: int
    text: str


def _splice(text: str, edits: list[Edit]) -> str:
    out = text
    for edit in sorted(edits, key=lambda e: e.offset, reverse=True):
        out = out[: edit.offset] + edit.text + out[edit.offset + edit.length :]
    return out


def _parse_nodes(fragment: str, *, expect_properties: bool = False) -> list[Node]:
    parser = _Parser(
        fragment, ParseOptions(allow_trailing_comma=True, allow_empty_content=True)
    )
    try:
        nodes = parser.parse_fragment_list(expect_properties=expect_properties)
    except ScanError:
        return []
    for node in nodes:
        for sub in node.walk():
            sub.source = fragment
    return nodes


def _find_replaced_node(root: Node, edit: Edit) -> Node | None:
    end = edit.offset + edit.length
    best: Node | None = None
    for node in root.walk():
        if (
            node.offset <= edit.offset
            and end <= node.end
            and (best is None or node.length < best.length)
        ):
            best = node
    return best


def _find_container(root: Node, offset: int) -> Node | None:
    best: Node | None = None
    for node in root.walk():
        if (
            isinstance(node, (ArrayNode, ObjectNode))
            and node.open_end <= offset <= node.close_offset
            and (best is None or node.length < best.length)
        ):
            best = node
    return best


def _insertion_index(container: Node, offset: int) -> int:
    children = container.children()
    for i, child in enumerate(children):
        if offset <= child.offset:
            return i
    return len(children)


def _apply_operations(
    root: Node, edits: list[Edit]
) -> tuple[Node, list[tuple[Node, Node]], list[tuple[Node, int, list[Node]]]] | None:
    operations: list[tuple[Node, Node]] = []
    insertions: list[tuple[Node, int, list[Node]]] = []
    new_root = root
    for edit in sorted(edits, key=lambda e: e.offset, reverse=True):
        node = _find_replaced_node(root, edit)
        if node is not None and edit.length > 0:
            nodes = _parse_nodes(edit.text)
            if len(nodes) != 1:
                return None
            if node is root:
                new_root = nodes[0]
                operations = []
                insertions = []
            else:
                operations.append((node, nodes[0]))
            continue
        if edit.length == 0:
            container = _find_container(root, edit.offset)
            if container is not None:
                expect_props = isinstance(container, ObjectNode)
                nodes = _parse_nodes(edit.text, expect_properties=expect_props)
                if not nodes:
                    return None
                insertions.append(
                    (container, _insertion_index(container, edit.offset), nodes)
                )
                continue
        return None
    return new_root, operations, insertions


def modify(
    text: str,
    edits: list[Edit],
    options: FormatOptions | None = None,
    errors: list | None = None,
) -> str:
    """Apply edits to a JSONC document and return the formatted result.

    Edits that exactly replace a node or insert values into an array or
    object are applied to the syntax tree and the document is re-printed
    with the given formatting options. Edits that cannot be mapped onto the
    tree fall back to raw text splicing for the whole operation.

    Args:
        text: The original document text.
        edits: The edits to apply, with offsets into the original text.
        options: Formatting options for the output.
        errors: Optional list that receives any parse errors found.

    Returns:
        The edited and formatted document text.
    """
    opts = options or FormatOptions()
    root = parse_tree(text, ParseOptions(allow_trailing_comma=True), errors)
    if root is None:
        return text if not edits else _splice(text, edits)
    if not edits:
        return format_node(root, text, opts)

    if len(edits) == 1 and edits[0].offset == 0 and edits[0].length == len(text):
        nodes = _parse_nodes(edits[0].text)
        if len(nodes) == 1:
            return format_node(nodes[0], edits[0].text, opts)
        return _splice(text, edits)

    applied = _apply_operations(root, edits)
    if applied is None:
        return _splice(text, edits)
    root, operations, insertions = applied

    for node, new_node in operations:
        _replace_node(node, new_node)
    for container, index, nodes in insertions:
        _insert_children(container, index, nodes)

    return _print_document(root, text, opts)


def _replace_node(node: Node, new_node: Node) -> None:
    new_node.parent = node.parent
    new_node.leading = node.leading
    parent = node.parent
    if parent is None:
        return
    if isinstance(parent, ArrayNode):
        parent.items[parent.items.index(node)] = new_node
    elif isinstance(parent, ObjectNode):
        parent.properties[parent.properties.index(node)] = new_node  # type: ignore[arg-type]
    elif isinstance(parent, PropertyNode):
        parent.value = new_node


def _insert_children(container: Node, index: int, nodes: list[Node]) -> None:
    if isinstance(container, ArrayNode):
        for i, node in enumerate(nodes):
            node.parent = container
            container.items.insert(index + i, node)
    elif isinstance(container, ObjectNode):
        for i, node in enumerate(nodes):
            node.parent = container
            container.properties.insert(index + i, node)  # type: ignore[arg-type]
