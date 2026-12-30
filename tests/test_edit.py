from jsonc_parser import Edit, FormatOptions, modify


DOC = """{
    "foo": [
        "bar"
    ],
    "baz": "qux"
}"""


def test_edit_replace_string():
    result = modify(DOC, [Edit(offset=DOC.index('"bar"'), length=5, text='"bazzy"')])
    assert '"bazzy"' in result
    assert '"qux"' in result


def test_edit_insert_array_element():
    text = '{"a": [1, 2]}'
    result = modify(text, [Edit(offset=text.index("]"), length=0, text="3")])
    assert result == '{"a": [1, 2, 3]}'


def test_edit_insert_array_element_multiline():
    text = '{\n    "a": [\n        1,\n        2\n    ]\n}'
    result = modify(text, [Edit(offset=text.index("]"), length=0, text="3")])
    assert result == '{\n    "a": [\n        1,\n        2,\n        3\n    ]\n}'


def test_edit_remove_last_array_element():
    text = "[\n    1,\n    2\n]"
    result = modify(text, [Edit(offset=text.index("2"), length=1, text="")])
    assert "2" not in result
    assert "1" in result


def test_edit_insert_object_property():
    text = '{\n    "a": 1\n}'
    result = modify(text, [Edit(offset=text.index("}"), length=0, text='"b": 2')])
    assert '"b": 2' in result
    assert '"a": 1' in result


def test_edit_insert_multiline_object_property():
    text = '{\n    "a": {\n        "b": 1,\n    },\n}\n'
    result = modify(
        text, [Edit(offset=text.rindex("}"), length=0, text='"c": {\n    "d": 2\n}')]
    )
    assert result == (
        '{\n    "a": {\n        "b": 1,\n    },\n'
        '    "c": {\n        "d": 2\n    },\n}\n'
    )


def test_edit_replace_whole_value():
    text = '{"a": 1}'
    result = modify(text, [Edit(offset=text.index("1"), length=1, text="[1, 2]")])
    assert result == '{"a": [1, 2]}'


def test_edit_whole_document():
    result = modify('{"a": 1}', [Edit(offset=0, length=8, text='{"b": 2}')])
    assert result == '{"b": 2}'


def test_edit_multiple_edits():
    text = '{"a": 1, "b": 2}'
    edits = [
        Edit(offset=text.index("1"), length=1, text="10"),
        Edit(offset=text.index("2"), length=1, text="20"),
    ]
    result = modify(text, edits)
    assert result == '{"a": 10, "b": 20}'


def test_edit_no_edits_formats():
    assert modify('{"a":1}', []) == '{"a": 1}'


def test_edit_raw_fallback():
    text = "plain text"
    result = modify(text, [Edit(offset=6, length=4, text="jsonc")])
    assert result == "plain jsonc"


def test_edit_custom_format_options():
    text = '{"a": 1}'
    result = modify(
        text, [Edit(offset=0, length=8, text='{"b": 2}')], FormatOptions(indent="\t")
    )
    assert result == '{"b": 2}'
