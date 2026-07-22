from devkit.mdstats import analyze, format_stats

DOC = (
    "# Title\n"
    "\n"
    "## Alpha\n"
    "Body text here.\n"
    "\n"
    "### Deep\n"
    "See [the docs](https://example.com) now.\n"
    "\n"
    "## Beta\n"
    "End.\n"
)


def test_analyze_counts():
    words, headings, links = analyze(DOC)
    assert words == 16
    assert headings == [(1, "Title"), (2, "Alpha"), (3, "Deep"), (2, "Beta")]
    assert links == 1


def test_format_full_output():
    assert format_stats(*analyze(DOC)) == (
        "words: 16\n"
        "headings: 4\n"
        "links: 1\n"
        "Title\n"
        "  Alpha\n"
        "    Deep\n"
        "  Beta\n"
    )


def test_images_and_bare_urls_are_not_links():
    _, _, links = analyze("see https://x.example and ![i](p.png)\n")
    assert links == 0


def test_setext_is_not_a_heading():
    words, headings, links = analyze("Underlined\n=========\n")
    assert headings == []
    assert format_stats(words, headings, links) == (
        "words: 2\nheadings: 0\nlinks: 0\n"
    )
