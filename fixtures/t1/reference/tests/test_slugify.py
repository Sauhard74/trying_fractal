from devkit.slugify import slugify_line, slugify_text


def test_basic_line():
    assert slugify_line("Hello, World!") == "hello-world"


def test_collapse_and_strip():
    assert slugify_line("  Multiple   Spaces  ") == "multiple-spaces"


def test_symbols_only_becomes_empty():
    assert slugify_line("!!!") == ""


def test_non_ascii_is_not_alnum():
    assert slugify_line("Café Über") == "caf-ber"


def test_text_line_count_preserved():
    assert slugify_text("A B\n\nC\n") == "a-b\n\nc\n"


def test_empty_text():
    assert slugify_text("") == ""
