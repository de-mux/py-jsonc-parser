from jsonc_parser import NodeKind, ParseError, ParseOptions, parse, parse_tree, visit


def test_parse_simple_object():
    assert parse('{"a": 1, "b": "two"}') == {"a": 1, "b": "two"}


def test_parse_nested():
    text = '{"arr": [1, 2.5, -3, 1e2, true, false, null], "o": {"x": []}}'
    assert parse(text) == {
        "arr": [1, 2.5, -3, 100.0, True, False, None],
        "o": {"x": []},
    }


def test_parse_top_level_scalars():
    assert parse("42") == 42
    assert parse('"str"') == "str"
    assert parse("true") is True
    assert parse("null") is None


def test_comments():
    text = """
    // line comment
    {
        /* block */
        "a": 1, // trailing
        "b": [
            1, /* inline */ 2
        ]
    }
    """
    assert parse(text) == {"a": 1, "b": [1, 2]}


def test_single_quoted_strings():
    assert parse("{'a': 'x'}") == {"a": "x"}


def test_string_escapes():
    assert parse(r'"a\nb\u0041\"c"') == 'a\nbA"c'


def test_trailing_comma_rejected_by_default():
    errors: list[ParseError] = []
    result = parse("[1, 2,]", errors=errors)
    assert result == [1, 2]
    assert errors and "trailing comma" in errors[0].message.lower()


def test_trailing_comma_allowed():
    assert parse("[1, 2,]", ParseOptions(allow_trailing_comma=True)) == [1, 2]
    assert parse('{"a": 1,}', ParseOptions(allow_trailing_comma=True)) == {"a": 1}


def test_empty_content():
    errors: list[ParseError] = []
    assert parse("", errors=errors) is None
    assert errors
    assert parse("", ParseOptions(allow_empty_content=True)) is None


def test_parse_error_location():
    errors: list[ParseError] = []
    parse("{: 2}", errors=errors)
    assert errors
    assert errors[0].offset == 1


def test_error_recovery_multiple_errors():
    errors: list[ParseError] = []
    parse("[1 2 3]", errors=errors)
    assert len(errors) >= 1


def test_scan_error_unterminated_string():
    errors: list[ParseError] = []
    assert parse('"abc', errors=errors) is None
    assert errors


def test_parse_tree_structure():

    root = parse_tree('{"a": [1, "two"]}')
    assert root is not None
    assert root.kind == NodeKind.OBJECT
    prop = root.properties[0]
    assert prop.key.value == "a"
    assert prop.value is not None
    assert prop.value.kind == NodeKind.ARRAY


def test_visit():

    root = parse_tree('{"a": [1, {"b": 2}]}')
    kinds: list = []
    visit(root, lambda node: kinds.append(node.kind) or True)
    assert NodeKind.OBJECT in kinds
    assert NodeKind.STRING in kinds
    assert kinds.count(NodeKind.NUMBER) == 2
