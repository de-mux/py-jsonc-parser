"""Parser for JSONC documents, producing values or a CST."""

from __future__ import annotations

from dataclasses import dataclass

from .cst import (
    ArrayNode,
    BooleanNode,
    Node,
    NodeKind,
    NullNode,
    NumberNode,
    ObjectNode,
    PropertyNode,
    StringNode,
)
from .scanner import ScanError, Token, TokenType, scan


class ParseError(Exception):
    """A JSONC parse error with a location in the source text."""

    def __init__(self, message: str, offset: int, length: int = 1) -> None:
        super().__init__(message)
        self.message = message
        self.offset = offset
        self.length = length


@dataclass(frozen=True)
class ParseOptions:
    """Options controlling JSONC parsing leniency."""

    allow_trailing_comma: bool = False
    allow_empty_content: bool = False


TRIVIA_KINDS = (TokenType.SPACE, TokenType.LINE_COMMENT, TokenType.BLOCK_COMMENT)

LEAF_NODE_TYPES = {
    TokenType.STRING: StringNode,
    TokenType.NUMBER: NumberNode,
    TokenType.TRUE: BooleanNode,
    TokenType.FALSE: BooleanNode,
    TokenType.NULL: NullNode,
}


class _Parser:
    def __init__(self, text: str, options: ParseOptions) -> None:
        self.text = text
        self.options = options
        self.errors: list[ParseError] = []
        self.tokens: list[Token] = []
        self.pos = 0
        self._trivia: list[Token] = []

    def run(self) -> Node | None:
        try:
            self.tokens = scan(self.text)
        except ScanError as err:
            self.errors.append(ParseError(err.message, err.offset, err.length))
            return None
        return self.parse_document()

    def parse_document(self) -> Node | None:
        tok = self._advance()
        trivia = self._take_trivia()
        if tok.kind == TokenType.EOF:
            if self.options.allow_empty_content:
                return None
            self.errors.append(ParseError("End of file expected", len(self.text), 0))
            return None
        root = self._parse_value(tok, trivia)
        tok = self._advance()
        if tok.kind != TokenType.EOF:
            self.errors.append(
                ParseError("End of file expected", tok.offset, tok.length)
            )
        return root

    def parse_fragment_list(self, *, expect_properties: bool = False) -> list[Node]:
        """Parse a fragment of comma separated values or properties."""
        self.tokens = scan(self.text)
        self.pos = 0
        self._trivia = []
        result: list[Node] = []
        while True:
            tok = self._advance()
            trivia = self._take_trivia()
            if tok.kind == TokenType.EOF:
                return result
            if tok.kind == TokenType.COMMA:
                continue
            if expect_properties:
                node = self._parse_property(tok, trivia)
            else:
                node = self._parse_value(tok, trivia)
            if node is None:
                return []
            result.append(node)
            sep = self._advance()
            if sep.kind == TokenType.EOF:
                return result

    def _advance(self) -> Token:
        while (
            self.pos < len(self.tokens) and self.tokens[self.pos].kind in TRIVIA_KINDS
        ):
            self._trivia.append(self.tokens[self.pos])
            self.pos += 1
        if self.pos < len(self.tokens):
            tok = self.tokens[self.pos]
            self.pos += 1
        else:
            tok = Token(TokenType.EOF, len(self.text), 0)
        return tok

    def _take_trivia(self) -> list[Token]:
        trivia = self._trivia
        self._trivia = []
        return trivia

    def _peek(self) -> Token:
        while (
            self.pos < len(self.tokens) and self.tokens[self.pos].kind in TRIVIA_KINDS
        ):
            self.pos += 1
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token(TokenType.EOF, len(self.text), 0)

    def _error(self, message: str, tok: Token) -> None:
        self.errors.append(ParseError(message, tok.offset, max(tok.length, 1)))

    def _recover(self) -> None:
        tok = self._peek()
        while tok.kind not in (
            TokenType.EOF,
            TokenType.COMMA,
            TokenType.BRACE_CLOSE,
            TokenType.BRACKET_CLOSE,
        ):
            self._advance()
            self._take_trivia()
            tok = self._peek()

    def _parse_value(self, tok: Token, trivia: list[Token]) -> Node | None:
        leaf_cls = LEAF_NODE_TYPES.get(tok.kind)
        if leaf_cls is not None:
            return self._leaf(leaf_cls, tok, trivia)
        if tok.kind == TokenType.BRACKET_OPEN:
            return self._parse_array(tok, trivia)
        if tok.kind == TokenType.BRACE_OPEN:
            return self._parse_object(tok, trivia)
        self._error("Value expected", tok)
        self._recover()
        return None

    def _leaf(self, cls: type, tok: Token, trivia: list[Token]) -> Node:
        node = cls(
            kind=cls_kind(cls),
            offset=offset_of(trivia, tok),
            end=tok.end,
            leading=trivia,
            token=tok,
        )
        node.raw = self.text[tok.offset : tok.end]
        return node

    def _check_trailing_comma(self, node: Node, last_comma: Token | None) -> None:
        if last_comma is None:
            return
        if not self.options.allow_trailing_comma:
            self._error("Trailing comma is not allowed", last_comma)
        else:
            node.trailing_comma = True

    def _parse_array(self, open_tok: Token, trivia: list[Token]) -> ArrayNode:
        node = ArrayNode(
            kind=NodeKind.ARRAY,
            offset=offset_of(trivia, open_tok),
            end=open_tok.end,
            leading=trivia,
            open_end=open_tok.end,
            close_offset=open_tok.end,
        )
        last_comma: Token | None = None
        while True:
            tok = self._advance()
            item_trivia = self._take_trivia()
            if tok.kind == TokenType.BRACKET_CLOSE:
                self._check_trailing_comma(node, last_comma)
                node.end = tok.end
                node.close_offset = tok.offset
                node.end_trivia = item_trivia
                break
            if tok.kind == TokenType.COMMA and not node.items:
                if not self.options.allow_trailing_comma:
                    self._error("Trailing comma is not allowed", tok)
                continue
            item = self._parse_value(tok, item_trivia)
            if item is not None:
                item.parent = node
                node.items.append(item)
            last_comma = None
            sep = self._advance()
            sep_trivia = self._take_trivia()
            if sep.kind == TokenType.COMMA:
                last_comma = sep
                continue
            if sep.kind == TokenType.BRACKET_CLOSE:
                self._check_trailing_comma(node, last_comma)
                node.end = sep.end
                node.close_offset = sep.offset
                node.end_trivia = sep_trivia
                break
            self._error("Expected ',' or ']'", sep)
            self._recover()
            tok = self._peek()
            if tok.kind == TokenType.BRACKET_CLOSE:
                node.end = tok.end
                node.close_offset = tok.offset
                break
        return node

    def _parse_object(self, open_tok: Token, trivia: list[Token]) -> ObjectNode:
        node = ObjectNode(
            kind=NodeKind.OBJECT,
            offset=offset_of(trivia, open_tok),
            end=open_tok.end,
            leading=trivia,
            open_end=open_tok.end,
            close_offset=open_tok.end,
        )
        last_comma: Token | None = None
        while True:
            tok = self._advance()
            prop_trivia = self._take_trivia()
            if tok.kind == TokenType.BRACE_CLOSE:
                self._check_trailing_comma(node, last_comma)
                node.end = tok.end
                node.close_offset = tok.offset
                node.end_trivia = prop_trivia
                break
            if tok.kind == TokenType.COMMA and not node.properties:
                if not self.options.allow_trailing_comma:
                    self._error("Trailing comma is not allowed", tok)
                continue
            prop = self._parse_property(tok, prop_trivia)
            if prop is not None:
                prop.parent = node
                node.properties.append(prop)
            last_comma = None
            sep = self._advance()
            sep_trivia = self._take_trivia()
            if sep.kind == TokenType.COMMA:
                last_comma = sep
                continue
            if sep.kind == TokenType.BRACE_CLOSE:
                self._check_trailing_comma(node, last_comma)
                node.end = sep.end
                node.close_offset = sep.offset
                node.end_trivia = sep_trivia
                break
            self._error("Expected ',' or '}'", sep)
            self._recover()
            tok = self._peek()
            if tok.kind == TokenType.BRACE_CLOSE:
                node.end = tok.end
                node.close_offset = tok.offset
                break
        return node

    def _parse_property(
        self, key_tok: Token, trivia: list[Token]
    ) -> PropertyNode | None:
        if key_tok.kind not in (TokenType.STRING, TokenType.NUMBER):
            self._error("Property key expected", key_tok)
            self._recover()
            return None
        key = self._leaf(
            StringNode if key_tok.kind == TokenType.STRING else NumberNode,
            key_tok,
            trivia,
        )
        prop = PropertyNode(
            kind=NodeKind.PROPERTY,
            offset=key.offset,
            end=key.end,
            leading=key.leading,
            key=key,
        )
        colon = self._advance()
        prop.colon_trivia = self._take_trivia()
        if colon.kind != TokenType.COLON:
            self._error("Expected ':'", colon)
            self._recover()
            prop.end = colon.end
            return prop
        value_tok = self._advance()
        value_trivia = self._take_trivia()
        value = self._parse_value(value_tok, value_trivia)
        prop.value = value
        if value is not None:
            value.parent = prop
        key.parent = prop
        prop.end = value.end if value is not None else colon.end
        return prop


def cls_kind(cls: type) -> NodeKind:
    return {
        StringNode: NodeKind.STRING,
        NumberNode: NodeKind.NUMBER,
        BooleanNode: NodeKind.BOOLEAN,
        NullNode: NodeKind.NULL,
    }[cls]


def offset_of(trivia: list[Token], tok: Token) -> int:
    return trivia[0].offset if trivia else tok.offset


def parse_tree(
    text: str,
    options: ParseOptions | None = None,
    errors: list[ParseError] | None = None,
) -> Node | None:
    """Parse a JSONC document into a concrete syntax tree.

    Args:
        text: The document text.
        options: Parsing options.
        errors: Optional list that receives any parse errors found.

    Returns:
        The root node of the CST, or None if the document has no content.
    """
    parser = _Parser(text, options or ParseOptions())
    root = parser.run()
    if errors is not None:
        errors.extend(parser.errors)
    return root


def to_value(node: Node | None) -> object:
    """Convert a CST node into a plain Python value."""
    if node is None:
        return None
    match node:
        case StringNode() | NumberNode() | BooleanNode():
            return node.value
        case NullNode():
            return None
        case ArrayNode():
            return [to_value(item) for item in node.items]
        case ObjectNode():
            return {
                prop.key.value: to_value(prop.value)  # type: ignore[union-attr]
                for prop in node.properties
                if prop.key is not None and prop.value is not None
            }
        case _:
            return None


def parse(
    text: str,
    options: ParseOptions | None = None,
    errors: list[ParseError] | None = None,
) -> object:
    """Parse a JSONC document into a plain Python value.

    Comments are stripped from the result.

    Args:
        text: The document text.
        options: Parsing options.
        errors: Optional list that receives any parse errors found.

    Returns:
        The parsed value, or None if parsing failed or content is empty.
    """
    root = parse_tree(text, options, errors)
    return to_value(root)


def visit(node: Node, visitor) -> None:
    """Visit a CST node and its descendants depth first.

    Args:
        node: The node to start visiting from.
        visitor: A callable invoked with each node. Return a false-y value
            to skip descending into the node's children.
    """
    if not visitor(node):
        return
    for child in node.children():
        visit(child, visitor)
