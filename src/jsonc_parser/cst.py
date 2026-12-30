"""Concrete syntax tree nodes for JSONC documents."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import TYPE_CHECKING


if TYPE_CHECKING:
    from collections.abc import Iterator

    from .scanner import Token


_ESCAPES = {
    '"': '"',
    "\\": "\\",
    "/": "/",
    "b": "\b",
    "f": "\f",
    "n": "\n",
    "r": "\r",
    "t": "\t",
}


class NodeKind(Enum):
    """Kinds of CST nodes."""

    OBJECT = auto()
    ARRAY = auto()
    PROPERTY = auto()
    STRING = auto()
    NUMBER = auto()
    BOOLEAN = auto()
    NULL = auto()


def decode_string(raw: str) -> str:
    """Decode a JSON string token, including its surrounding quotes."""
    body = raw[1:-1]
    out: list[str] = []
    i = 0
    n = len(body)
    while i < n:
        ch = body[i]
        if ch == "\\" and i + 1 < n:
            nxt = body[i + 1]
            if nxt == "u":
                out.append(chr(int(body[i + 2 : i + 6], 16)))
                i += 6
                continue
            if nxt in _ESCAPES:
                out.append(_ESCAPES[nxt])
                i += 2
                continue
        out.append(ch)
        i += 1
    return "".join(out)


@dataclass
class Node:
    """Base class for all CST nodes."""

    kind: NodeKind
    offset: int = 0
    end: int = 0
    leading: list[Token] = field(default_factory=list)
    parent: Node | None = None
    source: str | None = None

    @property
    def length(self) -> int:
        return self.end - self.offset

    def walk(self) -> Iterator[Node]:
        """Yield this node and all descendants, depth first."""
        yield self
        for child in self.children():
            yield from child.walk()

    def children(self) -> list[Node]:
        """Return the direct child nodes."""
        return []


@dataclass
class ObjectNode(Node):
    """An object literal: `{ ... }`."""

    open_end: int = 0
    close_offset: int = 0
    properties: list[PropertyNode] = field(default_factory=list)
    end_trivia: list[Token] = field(default_factory=list)
    trailing_comma: bool = False

    def children(self) -> list[Node]:
        return list(self.properties)


@dataclass
class ArrayNode(Node):
    """An array literal: `[ ... ]`."""

    open_end: int = 0
    close_offset: int = 0
    items: list[Node] = field(default_factory=list)
    end_trivia: list[Token] = field(default_factory=list)
    trailing_comma: bool = False

    def children(self) -> list[Node]:
        return list(self.items)


@dataclass
class PropertyNode(Node):
    """A single `key: value` pair inside an object."""

    key: LeafNode | None = None
    colon_trivia: list[Token] = field(default_factory=list)
    value: Node | None = None

    def children(self) -> list[Node]:
        result: list[Node] = []
        if self.key is not None:
            result.append(self.key)
        if self.value is not None:
            result.append(self.value)
        return result


@dataclass
class LeafNode(Node):
    """A scalar node backed by a single token."""

    token: Token | None = None
    raw: str = ""


@dataclass
class StringNode(LeafNode):
    """A string literal (single or double quoted)."""

    @property
    def value(self) -> str:
        return decode_string(self.raw)


@dataclass
class NumberNode(LeafNode):
    """A numeric literal."""

    @property
    def value(self) -> int | float:
        if "." in self.raw or "e" in self.raw or "E" in self.raw:
            return float(self.raw)
        return int(self.raw)


@dataclass
class BooleanNode(LeafNode):
    """A `true` or `false` literal."""

    @property
    def value(self) -> bool:
        return self.raw == "true"


@dataclass
class NullNode(LeafNode):
    """A `null` literal."""

    @property
    def value(self) -> None:
        return None
