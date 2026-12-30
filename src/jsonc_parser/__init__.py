"""Python port of microsoft/node-jsonc-parser."""

from .cst import (
    ArrayNode,
    BooleanNode,
    LeafNode,
    Node,
    NodeKind,
    NullNode,
    NumberNode,
    ObjectNode,
    PropertyNode,
    StringNode,
)
from .modifier import Edit, modify
from .parser import ParseError, ParseOptions, parse, parse_tree, visit
from .printer import FormatOptions
from .printer import format_document as _format_document
from .scanner import ScanError, TokenType


def format_document(
    text: str,
    options: FormatOptions | None = None,
    errors: list[ParseError] | None = None,
) -> str:
    """Format a JSONC document.

    Args:
        text: The document text.
        options: Formatting options.
        errors: Optional list that receives any parse errors found.

    Returns:
        The formatted document text.
    """
    return _format_document(text, options, errors)


__all__ = [
    "ArrayNode",
    "BooleanNode",
    "Edit",
    "FormatOptions",
    "LeafNode",
    "Node",
    "NodeKind",
    "NullNode",
    "NumberNode",
    "ObjectNode",
    "ParseError",
    "ParseOptions",
    "PropertyNode",
    "ScanError",
    "StringNode",
    "TokenType",
    "format_document",
    "modify",
    "parse",
    "parse_tree",
    "visit",
]
