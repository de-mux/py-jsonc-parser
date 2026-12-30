# py-jsonc-parser

Python port of
[microsoft/node-jsonc-parser](https://github.com/microsoft/node-jsonc-parser).

Parses JSONC (JSON with comments, single-quoted strings, trailing commas behind
an option) into plain Python values or a concrete syntax tree, and supports
formatting and formatting-aware edits.

## API

- `parse(text, options?, errors?) -> value` — parse JSONC into a Python value
- `parse_tree(text, options?, errors?) -> Node` — parse into a CST
- `visit(node, visitor)` — depth-first CST traversal
- `format_document(text, options?) -> str` — reformat a document
- `modify(text, edits, options?) -> str` — apply `Edit` operations with
  formatting-aware output

### Examples

#### parse

Comments are stripped from the result.

```python
from jsonc_parser import parse, ParseOptions

text = """{
  // a comment
  'name': 'jsonc',
  "version": "1.0",
}"""

value = parse(text, ParseOptions(allow_trailing_comma=True))
# {'name': 'jsonc', 'version': '1.0'}
```

Pass an `errors` list to collect diagnostics instead of raising:

```python
from jsonc_parser import parse, ParseError

errors: list[ParseError] = []
parse("{invalid}", errors=errors)
# errors now holds ParseError entries with offset/length
```

#### parse_tree

```python
from jsonc_parser import parse_tree

tree = parse_tree('{"a": 1}')
# ObjectNode with a PropertyNode child; inspect via node.offset,
# node.length, node.kind (NodeKind), and node.children()
```

#### visit

```python
from jsonc_parser import parse_tree, visit

tree = parse_tree('{"a": 1, "b": [true, null]}')


def show(node):
    print(type(node).__name__, node.offset)
    return True  # return a false-y value to skip this node's children


visit(tree, show)
# ObjectNode 0, PropertyNode 1, StringNode 1, NumberNode 5, ...
```

#### format_document

```python
from jsonc_parser import format_document, FormatOptions

# single-line input stays single-line; spacing is normalized
format_document('{"a":1,  "b":[1,2]}')
# '{"a": 1, "b": [1, 2]}'

# multi-line documents are re-indented
format_document('{\n"a":1,\n"b":[1,2]\n}')
# '{\n    "a": 1,\n    "b": [1, 2]\n}'

# comments and other trivia are preserved
format_document('{\n  // keep me\n  "a": 1\n}', FormatOptions(indent="  "))
# '{\n  // keep me\n  "a": 1\n}'
```

#### modify

```python
from jsonc_parser import modify, Edit

src = '{\n    "a": 1\n}'

# replace the value of "a" with 2
modify(src, [Edit(11, 1, "2")])
# '{\n    "a": 2\n}'

# insert a new property (zero-length edit)
modify(src, [Edit(12, 0, ',\n    "b": 2')])
# '{\n    "a": 1,\n    "b": 2\n}'
```

## Deviations from the TypeScript original

- `modify` re-prints the whole document from the CST rather than preserving
  untouched regions byte-for-byte. Edits that cannot be mapped onto the tree
  fall back to raw text splicing (no reformatting).

## Development

```sh
pip install -e '.[dev]'
pytest
```
