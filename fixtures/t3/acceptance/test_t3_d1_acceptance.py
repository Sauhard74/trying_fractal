"""Hidden acceptance tests for spec-d1 (template inheritance), fixture T3.

Fully self-contained: no network, no third-party imports beyond pytest. The
run repo's generator is exercised through the real build (`python
sitegen.py`) in a throwaway copy — see conftest.py. Scoring procedure:

    pytest acceptance/ -v

The templates the tests rely on are written by the tests themselves, so
expectations do not depend on the run repo's own template files.
"""

from string import Template

# Known templates written by the tests. PAGE is a body fragment; BASE is a
# full shell with unmistakable markers.
PAGE_TEMPLATE = "<article>\n<h2>$title</h2>\n$content\n</article>\n"
BASE_V1 = (
    "<!DOCTYPE html>\n<html>\n<head><title>$title</title></head>\n"
    "<body class=\"shell-v1\">\n$content\n</body>\n</html>\n"
)
BASE_V2 = (
    "<!DOCTYPE html>\n<html>\n<head><title>$title</title></head>\n"
    "<body class=\"shell-v2\">\n$content\n</body>\n</html>\n"
)

TEMPLATED_MD = (
    "---\ntitle: Hello\ntemplate: base.html\n---\n"
    "# Hi there\n\nSome text with [a link](https://example.com).\n"
)
TEMPLATED_HTML = (
    '<h1>Hi there</h1>\n'
    '<p>Some text with <a href="https://example.com">a link</a>.</p>'
)
PLAIN_MD = "---\ntitle: Plain\n---\nJust text.\n"
PLAIN_HTML = "<p>Just text.</p>"


def compose_page(title, content):
    """Step 1 of the spec's composition rule: page template supplies body."""
    return Template(PAGE_TEMPLATE).substitute(title=title, content=content)


def compose_shell(base, title, body):
    """Step 2: the named template wraps the body."""
    return Template(base).substitute(title=title, content=body)


def test_templated_page_renders_inside_base_shell(site):
    site.template("page.html", PAGE_TEMPLATE)
    site.template("base.html", BASE_V1)
    site.content("hello", TEMPLATED_MD)
    result = site.build()
    assert result.returncode == 0, result.stderr

    expected = compose_shell(BASE_V1, "Hello", compose_page("Hello", TEMPLATED_HTML))
    assert site.dist("hello.html") == expected


def test_untemplated_page_renders_exactly_as_before(site):
    site.template("page.html", PAGE_TEMPLATE)
    site.template("base.html", BASE_V1)  # present but must not be used
    site.content("plain", PLAIN_MD)
    result = site.build()
    assert result.returncode == 0, result.stderr

    assert site.dist("plain.html") == compose_page("Plain", PLAIN_HTML)


def test_base_edit_changes_every_templated_page(site):
    site.template("page.html", PAGE_TEMPLATE)
    site.template("base.html", BASE_V1)
    site.content("alpha", "---\ntitle: A\ntemplate: base.html\n---\na\n")
    site.content("beta", "---\ntitle: B\ntemplate: base.html\n---\nb\n")
    site.content("plain", PLAIN_MD)

    result = site.build()
    assert result.returncode == 0, result.stderr
    assert 'class="shell-v1"' in site.dist("alpha.html")
    assert 'class="shell-v1"' in site.dist("beta.html")
    plain_before = site.dist("plain.html")
    assert "shell-v1" not in plain_before

    # editing base.html changes every page that uses it, and no others
    site.template("base.html", BASE_V2)
    result = site.build()
    assert result.returncode == 0, result.stderr
    for slug in ("alpha", "beta"):
        assert 'class="shell-v2"' in site.dist(f"{slug}.html")
        assert "shell-v1" not in site.dist(f"{slug}.html")
    assert site.dist("plain.html") == plain_before


def test_missing_template_fails_cleanly(site):
    site.template("page.html", PAGE_TEMPLATE)
    site.content("ghost", "---\ntitle: G\ntemplate: ghost.html\n---\ng\n")
    result = site.build()
    assert result.returncode != 0, (
        f"naming a missing template must fail the build; got exit 0 "
        f"(stdout: {result.stdout!r})"
    )
    assert "error: template not found: ghost.html" in result.stderr


def test_template_key_is_not_leaked_into_output(site):
    site.template("page.html", PAGE_TEMPLATE)
    site.template("base.html", BASE_V1)
    site.content("hello", TEMPLATED_MD)
    result = site.build()
    assert result.returncode == 0, result.stderr
    assert "template:" not in site.dist("hello.html")


def test_seed_build_still_works(site):
    """Smoke test on the run repo's own templates (passes on the seed too)."""
    site.content("zebra", "---\ntitle: Zed\n---\nz\n")
    site.content("apple", "---\ntitle: Ay\n---\na\n")
    result = site.build()
    assert result.returncode == 0, result.stderr
    assert "Zed" in site.dist("zebra.html")
    index = site.dist("index.html")
    assert index.index('href="apple.html"') < index.index('href="zebra.html"')
