"""Tokenizer for JSONC (JSON with comments) documents."""

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    """Kinds of tokens produced by the scanner."""

    SPACE = auto()
    LINE_COMMENT = auto()
    BLOCK_COMMENT = auto()
    BRACE_OPEN = auto()
    BRACE_CLOSE = auto()
    BRACKET_OPEN = auto()
    BRACKET_CLOSE = auto()
    COMMA = auto()
    COLON = auto()
    STRING = auto()
    NUMBER = auto()
    TRUE = auto()
    FALSE = auto()
    NULL = auto()
    EOF = auto()


class ScanError(Exception):
    """Raised when the scanner cannot continue."""

    def __init__(self, message: str, offset: int, length: int = 1) -> None:
        super().__init__(message)
        self.message = message
        self.offset = offset
        self.length = length


WHITESPACE = " \t\r\n"

SIMPLE_TOKENS = {
    "{": TokenType.BRACE_OPEN,
    "}": TokenType.BRACE_CLOSE,
    "[": TokenType.BRACKET_OPEN,
    "]": TokenType.BRACKET_CLOSE,
    ",": TokenType.COMMA,
    ":": TokenType.COLON,
}


@dataclass(frozen=True)
class Token:
    """A single lexical token with its position in the source text."""

    kind: TokenType
    offset: int
    length: int

    @property
    def end(self) -> int:
        return self.offset + self.length


def _scan_whitespace(text: str, pos: int, n: int) -> int:
    while pos < n and text[pos] in WHITESPACE:
        pos += 1
    return pos


def _scan_line_comment(text: str, pos: int, n: int) -> int:
    while pos < n and text[pos] not in "\r\n":
        pos += 1
    return pos


def _scan_block_comment(text: str, pos: int, n: int, start: int) -> int:
    pos += 2
    while pos < n:
        if text[pos] == "*" and pos + 1 < n and text[pos + 1] == "/":
            return pos + 2
        pos += 1
    raise ScanError("Unexpected input", start, pos - start)


def _scan_string(text: str, pos: int, n: int, start: int) -> int:
    quote = text[start]
    pos += 1
    while pos < n:
        c = text[pos]
        if c == "\\":
            pos += 2
            continue
        if c == quote:
            return pos + 1
        pos += 1
    raise ScanError("Unterminated string", start, pos - start)


def _scan_number(text: str, pos: int, n: int) -> int:
    pos += 1
    while pos < n and text[pos].isdigit():
        pos += 1
    if pos < n and text[pos] == ".":
        pos += 1
        while pos < n and text[pos].isdigit():
            pos += 1
    if pos < n and text[pos] in "eE":
        pos += 1
        if pos < n and text[pos] in "+-":
            pos += 1
        while pos < n and text[pos].isdigit():
            pos += 1
    return pos


def scan(text: str) -> list[Token]:
    """Tokenize a JSONC document.

    Args:
        text: The document text to tokenize.

    Returns:
        The list of tokens, in source order. Whitespace and comments are
        emitted as SPACE, LINE_COMMENT and BLOCK_COMMENT tokens.

    Raises:
        ScanError: If an invalid character or unterminated string is found.
    """
    tokens: list[Token] = []
    pos = 0
    n = len(text)
    while pos < n:
        ch = text[pos]
        start = pos
        if ch in WHITESPACE:
            kind = TokenType.SPACE
            pos = _scan_whitespace(text, pos, n)
        elif ch == "/" and pos + 1 < n and text[pos + 1] == "/":
            kind = TokenType.LINE_COMMENT
            pos = _scan_line_comment(text, pos, n)
        elif ch == "/" and pos + 1 < n and text[pos + 1] == "*":
            kind = TokenType.BLOCK_COMMENT
            pos = _scan_block_comment(text, pos, n, start)
        elif ch in {'"', "'"}:
            kind = TokenType.STRING
            pos = _scan_string(text, pos, n, start)
        elif ch == "-" or ch.isdigit():
            kind = TokenType.NUMBER
            pos = _scan_number(text, pos, n)
        elif text.startswith("true", pos):
            kind = TokenType.TRUE
            pos += 4
        elif text.startswith("false", pos):
            kind = TokenType.FALSE
            pos += 5
        elif text.startswith("null", pos):
            kind = TokenType.NULL
            pos += 4
        elif ch in SIMPLE_TOKENS:
            kind = SIMPLE_TOKENS[ch]
            pos += 1
        else:
            raise ScanError("Expected value", pos, 1)
        tokens.append(Token(kind, start, pos - start))
    return tokens
