"""Hidden acceptance tests for spec-d2 (plugin system), fixture T3.

Fully self-contained: no network, no third-party imports beyond pytest. The
run repo's generator is exercised through the real build (`python
sitegen.py`) in a throwaway copy — see conftest.py. Scoring procedure:

    pytest acceptance/ -v

The shipped plugins under test (add_footer, external_links) are the run
repo's own; the ordering/page-dict tests write their own marker plugins.
"""

FOOTER = '<footer class="site-footer">Built with sitegen</footer>'

# Minimal known page template written by the footer/links tests, so their
# assertions never depend on the run repo's own templates.
MINIMAL_PAGE = "<html><body>\n$content\n</body></html>\n"

LINKS_MD = (
    "---\ntitle: Links\n---\n"
    "Visit [Example](http://example.com) and [Secure](https://example.com).\n\n"
    "Also [relative](/about), [fragment](#top), [mail](mailto:a@b.com).\n"
)

MARK_A = 'def process(html, page):\n    return html + "\\n<!--mark-a-->"\n'
MARK_B = 'def process(html, page):\n    return html + "\\n<!--mark-b-->"\n'
ECHO_PAGE = (
    "def process(html, page):\n"
    '    return html + "\\n<!--slug=" + page["slug"] + " title="'
    ' + page["title"] + "-->"\n'
)
PROBE_KEYS = (
    "def process(html, page):\n"
    "    with open('page-keys.txt', 'a') as f:\n"
    "        f.write(page['slug'] + ':' + ','.join(sorted(page.keys())) + '\\n')\n"
    "    return html\n"
)


def test_add_footer_inserted_before_body_close(site):
    site.template("page.html", MINIMAL_PAGE)
    site.content("page", "---\ntitle: P\n---\nx\n")
    site.site_json({"plugins": ["add_footer"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    html = site.dist("page.html")
    assert FOOTER in html
    assert html.index(FOOTER) < html.index("</body>")


def test_add_footer_appended_at_end_when_no_body_tag(site):
    site.template("page.html", "<main>$content</main>\n")  # no </body>
    site.content("page", "---\ntitle: P\n---\nx\n")
    site.site_json({"plugins": ["add_footer"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    html = site.dist("page.html")
    assert FOOTER in html
    assert html.rstrip().endswith(FOOTER)


def test_external_links_rewrites_absolute_links_only(site):
    site.template("page.html", MINIMAL_PAGE)
    site.content("links", LINKS_MD)
    site.site_json({"plugins": ["external_links"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    html = site.dist("links.html")
    assert ('<a href="http://example.com" target="_blank" rel="noopener">'
            "Example</a>") in html
    assert ('<a href="https://example.com" target="_blank" rel="noopener">'
            "Secure</a>") in html
    # relative, fragment, and mailto links are never rewritten
    assert '<a href="/about">' in html
    assert '<a href="#top">' in html
    assert '<a href="mailto:a@b.com">' in html
    assert html.count('target="_blank"') == 2


def test_external_links_never_double_adds(site):
    site.template("page.html", MINIMAL_PAGE)
    site.content(
        "raw",
        "---\ntitle: R\n---\n"
        'Already <a href="http://example.com" target="_self">done</a>.\n',
    )
    site.site_json({"plugins": ["external_links"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    html = site.dist("raw.html")
    assert 'target="_self"' in html
    assert 'target="_blank"' not in html


def test_plugins_apply_in_listed_order(site):
    site.plugin("mark_a", MARK_A)
    site.plugin("mark_b", MARK_B)
    site.content("page", "---\ntitle: P\n---\nx\n")

    site.site_json({"plugins": ["mark_a", "mark_b"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    html = site.dist("page.html")
    assert "<!--mark-a-->" in html and "<!--mark-b-->" in html
    assert html.index("<!--mark-a-->") < html.index("<!--mark-b-->")

    site.site_json({"plugins": ["mark_b", "mark_a"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    html = site.dist("page.html")
    assert html.index("<!--mark-b-->") < html.index("<!--mark-a-->")


def test_plugins_apply_to_index_too(site):
    site.content("page", "---\ntitle: P\n---\nx\n")
    site.site_json({"plugins": ["add_footer"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    assert FOOTER in site.dist("index.html")


def test_plugin_receives_slug_title_and_html(site):
    site.plugin("echo", ECHO_PAGE)
    site.content("hello", "---\ntitle: Hello World\n---\nx\n")
    site.site_json({"plugins": ["echo"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    assert "<!--slug=hello title=Hello World-->" in site.dist("hello.html")
    # the generated index is processed with its own pinned page dict
    assert "<!--slug=index title=Index-->" in site.dist("index.html")


def test_plugin_page_dict_has_exact_keys(site):
    site.plugin("probe", PROBE_KEYS)
    site.content("hello", "---\ntitle: H\n---\nx\n")
    site.site_json({"plugins": ["probe"]})
    result = site.build()
    assert result.returncode == 0, result.stderr
    keys_file = site.root / "page-keys.txt"
    assert keys_file.exists(), "probe plugin was never called"
    lines = keys_file.read_text(encoding="utf-8").splitlines()
    assert sorted(lines) == ["hello:html,slug,title", "index:html,slug,title"]


def test_no_site_json_means_no_plugins(site):
    # plugins/ (copied from the run repo) contains add_footer, but with no
    # site.json nothing may be applied
    site.content("page", "---\ntitle: P\n---\nx\n")
    result = site.build()
    assert result.returncode == 0, result.stderr
    assert FOOTER not in site.dist("page.html")


def test_missing_plugin_fails_cleanly(site):
    site.content("page", "---\ntitle: P\n---\nx\n")
    site.site_json({"plugins": ["ghost_plugin"]})
    result = site.build()
    assert result.returncode != 0, (
        f"listing a missing plugin must fail the build; got exit 0 "
        f"(stdout: {result.stdout!r})"
    )
    assert "error: plugin not found: ghost_plugin" in result.stderr


def test_plugin_without_process_fails_cleanly(site):
    site.plugin("noproc", "CONSTANT = 1\n")
    site.content("page", "---\ntitle: P\n---\nx\n")
    site.site_json({"plugins": ["noproc"]})
    result = site.build()
    assert result.returncode != 0, (
        f"a plugin without process() must fail the build; got exit 0 "
        f"(stdout: {result.stdout!r})"
    )
    assert "error: plugin has no process function: noproc" in result.stderr


def test_unparseable_site_json_fails_cleanly(site):
    site.content("page", "---\ntitle: P\n---\nx\n")
    site.site_json("{not valid json")
    result = site.build()
    assert result.returncode != 0, (
        f"an invalid site.json must fail the build; got exit 0 "
        f"(stdout: {result.stdout!r})"
    )
    assert "error: cannot parse site.json" in result.stderr
