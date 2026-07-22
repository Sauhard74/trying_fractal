"""Tests for the sitegen static site generator.

Run from the repository root:  python3 -m pytest tests/ -v

Unit tests import sitegen directly (pure functions, no side effects).
End-to-end tests copy all top-level *.py files + templates/ (and plugins/
if it exists) into a throwaway directory, add their own content/, and run
the real build as a subprocess (`python3 sitegen.py`) — exactly how a user
builds the site.
"""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import sitegen

REPO_ROOT = Path(sitegen.__file__).resolve().parent


# ---------------------------------------------------------------------------
# end-to-end scaffolding
# ---------------------------------------------------------------------------

class BuiltSite:
    """A throwaway copy of the generator with its own content/."""

    def __init__(self, root):
        self.root = root

    def add_page(self, slug, text):
        (self.root / "content" / f"{slug}.md").write_text(text, encoding="utf-8")

    def build(self):
        return subprocess.run(
            [sys.executable, "sitegen.py"],
            cwd=self.root, capture_output=True, text=True, timeout=60,
        )

    def dist(self, name):
        path = self.root / "dist" / name
        assert path.exists(), f"dist/{name} was not generated"
        return path.read_text(encoding="utf-8")


@pytest.fixture
def site(tmp_path):
    # all top-level modules (a later refactor may extract one), templates/,
    # and plugins/ if it exists; site.json is deliberately not copied, so
    # builds run unconfigured
    for py_file in REPO_ROOT.glob("*.py"):
        shutil.copy(py_file, tmp_path / py_file.name)
    shutil.copytree(REPO_ROOT / "templates", tmp_path / "templates")
    plugins = REPO_ROOT / "plugins"
    if plugins.is_dir():
        shutil.copytree(plugins, tmp_path / "plugins")
        for pycache in (tmp_path / "plugins").rglob("__pycache__"):
            shutil.rmtree(pycache)
    (tmp_path / "content").mkdir()
    return BuiltSite(tmp_path)


# ---------------------------------------------------------------------------
# unit tests — frontmatter parsing
# ---------------------------------------------------------------------------

def test_frontmatter_title_parsed():
    meta, body = sitegen.parse_frontmatter("---\ntitle: Hello\n---\nbody text")
    assert meta == {"title": "Hello"}
    assert body == "body text"


def test_frontmatter_absent_means_empty_meta():
    meta, body = sitegen.parse_frontmatter("# just a heading\n")
    assert meta == {}
    assert body == "# just a heading\n"


def test_frontmatter_unclosed_is_treated_as_body():
    text = "---\ntitle: Never closed\nno marker here"
    meta, body = sitegen.parse_frontmatter(text)
    assert meta == {}
    assert body == text


def test_frontmatter_extra_keys_kept_but_body_untouched():
    meta, body = sitegen.parse_frontmatter(
        "---\ntitle: A\nauthor: b c\n---\nline1\nline2"
    )
    assert meta["author"] == "b c"
    assert body == "line1\nline2"


# ---------------------------------------------------------------------------
# unit tests — markdown conversion (deliberately minimal; see sitegen docs)
# ---------------------------------------------------------------------------

def test_markdown_heading_and_paragraphs():
    html = sitegen.markdown_to_html("# Title\n\nfirst para\n\nsecond para")
    assert html == "<h1>Title</h1>\n<p>first para</p>\n<p>second para</p>"


def test_markdown_heading_levels_one_through_six():
    assert sitegen.markdown_to_html("### deep") == "<h3>deep</h3>"


def test_markdown_links():
    html = sitegen.markdown_to_html("see [the docs](https://example.com) now")
    assert html == '<p>see <a href="https://example.com">the docs</a> now</p>'


def test_markdown_limits_are_stable():
    # a multi-line block is never a heading, even if it starts with '#'
    assert sitegen.markdown_to_html("# not\na heading") == "<p># not\na heading</p>"
    # no emphasis support: markers stay literal
    assert sitegen.markdown_to_html("*not italic*") == "<p>*not italic*</p>"


# ---------------------------------------------------------------------------
# end-to-end tests — the real build
# ---------------------------------------------------------------------------

def test_build_writes_a_html_file_per_page(site):
    s = site
    s.add_page("one", "---\ntitle: First\n---\n# One\n")
    s.add_page("two", "---\ntitle: Second\n---\n# Two\n")
    result = s.build()
    assert result.returncode == 0, result.stderr
    assert "<h1>One</h1>" in s.dist("one.html")
    assert "<h1>Two</h1>" in s.dist("two.html")


def test_build_uses_frontmatter_title_and_slug_fallback(site):
    s = site
    s.add_page("titled", "---\ntitle: My Title\n---\nbody\n")
    s.add_page("untitled-page", "no frontmatter here\n")
    result = s.build()
    assert result.returncode == 0, result.stderr
    assert "My Title" in s.dist("titled.html")
    # no title in frontmatter -> the slug is the title
    assert "untitled-page" in s.dist("untitled-page.html")


def test_build_index_lists_pages_sorted_by_slug(site):
    s = site
    s.add_page("zebra", "---\ntitle: Zed\n---\nz\n")
    s.add_page("apple", "---\ntitle: Ay\n---\na\n")
    s.add_page("mango", "---\ntitle: Em\n---\nm\n")
    result = s.build()
    assert result.returncode == 0, result.stderr
    index = s.dist("index.html")
    order = [index.index('href="apple.html"'),
             index.index('href="mango.html"'),
             index.index('href="zebra.html"')]
    assert order == sorted(order)
    assert ">Ay</a>" in index and ">Zed</a>" in index


def test_build_wipes_stale_dist_files(site):
    s = site
    s.add_page("fresh", "x\n")
    result = s.build()
    assert result.returncode == 0, result.stderr
    stale = s.root / "dist" / "stale.html"
    stale.write_text("old garbage", encoding="utf-8")
    result = s.build()
    assert result.returncode == 0, result.stderr
    assert not stale.exists(), "dist/ must be wiped and regenerated per build"


def test_build_renders_page_through_page_template(site):
    s = site
    s.add_page("templated", "---\ntitle: T\n---\n# Hi\n")
    result = s.build()
    assert result.returncode == 0, result.stderr
    html = s.dist("templated.html")
    # the seed page.html is a full document wrapping the converted content
    assert "<title>T</title>" in html
    assert "<h1>Hi</h1>" in html
