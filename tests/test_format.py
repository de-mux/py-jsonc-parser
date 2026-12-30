from jsonc_parser import FormatOptions, format_document


def test_format_normalizes_spacing():
    text = '{"a":1,"b":[1,2]}'
    assert format_document(text) == '{"a": 1, "b": [1, 2]}'


def test_format_multiline():
    text = '{\n"a": 1,\n"b": [\n1,\n2\n]\n}'
    assert (
        format_document(text)
        == '{\n    "a": 1,\n    "b": [\n        1,\n        2\n    ]\n}'
    )


def test_format_inline():
    text = '{ "a": 1 }'
    assert format_document(text) == '{"a": 1}'


def test_format_no_space():
    assert format_document('{"a": 1}', FormatOptions(insert_space=False)) == '{"a":1}'


def test_format_empty_containers():
    assert format_document('{"a": {}, "b": []}') == '{"a": {}, "b": []}'


def test_format_multiline_empty_containers():
    text = '{\n"a": {},\n"b": []\n}'
    assert format_document(text) == '{\n    "a": {},\n    "b": []\n}'


def test_format_preserves_comments():
    text = '{\n    // hi\n    "a": 1\n}'
    assert "// hi" in format_document(text)


def test_format_custom_eol():
    text = '{\n"a": 1\n}'
    assert format_document(text, FormatOptions(eol="\r\n")) == '{\r\n    "a": 1\r\n}'


def test_format_preserves_trailing_comma():
    from jsonc_parser import ParseOptions, parse_tree

    text = "[1, 2,]"
    root = parse_tree(text, ParseOptions(allow_trailing_comma=True))
    assert root is not None
    assert root.trailing_comma is True
