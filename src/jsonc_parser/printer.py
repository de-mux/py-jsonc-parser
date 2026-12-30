"""Re-print a JSONC CST, either fully formatted or preserving source."""

from __future__ import annotations

from dataclasses import dataclass

from .cst import ArrayNode, LeafNode, Node, ObjectNode, PropertyNode
from .parser import parse_tree
from .scanner import TokenType


@dataclass(frozen=True)
class FormatOptions:
    """Options controlling how a CST is printed back to text."""

    eol: str = "\n"
    insert_space: bool = True
    indent: str = "    "


def is_multiline(node: Node, text: str) -> bool:
    """Check whether a node spans multiple lines or contains comments."""
    if isinstance(node, (ArrayNode, ObjectNode)):
        inner = text[node.open_end : node.close_offset]
        if "\n" in inner:
            return True
        return any(is_multiline(child, text) for child in node.children())
    span = text[node.offset : node.end]
    return "\n" in span


def _has_comment(trivia: list) -> bool:
    return any(
        t.kind in (TokenType.LINE_COMMENT, TokenType.BLOCK_COMMENT) for t in trivia
    )


def format_node(node: Node, text: str, options: FormatOptions, level: int = 0) -> str:
    """Print a CST node as fully formatted text."""
    buf: list[str] = []
    _print(node, text, options, level, buf)
    return "".join(buf)


def format_document(
    text: str, options: FormatOptions | None = None, errors: list | None = None
) -> str:
    """Format a JSONC document."""
    root = parse_tree(text, None, errors)
    if root is None:
        return text
    return format_node(root, text, options or FormatOptions())


def _nl(options: FormatOptions, level: int, buf: list[str]) -> None:
    buf.append(options.eol)
    buf.append(options.indent * level)


def _append_trivia_comments(
    trivia: list, text: str, options: FormatOptions, level: int, buf: list[str]
) -> None:
    for tok in trivia:
        if tok.kind in (TokenType.LINE_COMMENT, TokenType.BLOCK_COMMENT):
            buf.append(text[tok.offset : tok.end])
            _nl(options, level, buf)


def _print_property(
    node: PropertyNode, text: str, options: FormatOptions, level: int, buf: list[str]
) -> None:
    assert node.key is not None
    _print(node.key, text, options, level, buf)
    for tok in node.colon_trivia:
        if tok.kind in (TokenType.LINE_COMMENT, TokenType.BLOCK_COMMENT):
            buf.append(options.eol + options.indent * level)
            buf.append(text[tok.offset : tok.end])
    buf.append(":")
    if options.insert_space:
        buf.append(" ")
    if node.value is not None:
        _print(node.value, text, options, level, buf)


def _print_collection(
    node: Node, text: str, options: FormatOptions, level: int, buf: list[str]
) -> None:
    if isinstance(node, ObjectNode):
        open_raw, close_raw = "{", "}"
    else:
        open_raw, close_raw = "[", "]"
    children = node.children()
    buf.append(open_raw)
    if not children:
        buf.append(close_raw)
        return

    multiline = is_multiline(node, text)
    last = len(children) - 1
    for i, child in enumerate(children):
        if multiline:
            _nl(options, level + 1, buf)
            _append_trivia_comments(child.leading, text, options, level + 1, buf)
            _print(child, text, options, level + 1, buf)
            if i < last or node.trailing_comma:
                buf.append(",")
        else:
            if i > 0:
                buf.append(", ")
            _print(child, text, options, level, buf)
            if i == last and node.trailing_comma:
                buf.append(",")
    if multiline:
        _nl(options, level, buf)
        _append_trivia_comments(node.end_trivia, text, options, level, buf)
    buf.append(close_raw)


def _print(
    node: Node, text: str, options: FormatOptions, level: int, buf: list[str]
) -> None:
    if isinstance(node, LeafNode):
        buf.append(node.raw)
    elif isinstance(node, PropertyNode):
        _print_property(node, text, options, level, buf)
    else:
        _print_collection(node, text, options, level, buf)
