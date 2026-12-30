from jsonc_parser import Edit, FormatOptions, format_document, modify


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


def test_format_multiline_roundtrip_with_trailing_commas():
    text = '{\n    "a": [\n        1,\n        2,\n    ],\n}\n'
    assert format_document(text) == text


def test_format_preserves_comments_in_empty_container():
    text = '{\n    "a": [\n        // one\n    ],\n}\n'
    assert format_document(text) == text


def test_format_preserves_end_comment_indent():
    text = '{\n    "a": [\n        1,\n        // note\n    ],\n}\n'
    assert format_document(text) == text


def test_modify_preserves_trailing_commas_and_comments():
    text = '{\n    "a": [\n        1,\n        // note\n    ],\n}\n'
    result = modify(text, [Edit(offset=text.index("1"), length=1, text="2")])
    assert result == '{\n    "a": [\n        2,\n        // note\n    ],\n}\n'
