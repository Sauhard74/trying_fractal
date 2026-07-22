# Day 2: Add a plugin system to sitegen

This repository contains a small, working static site generator (Python
standard library only) which you extended yesterday with template
inheritance. Your job today is to add one feature: a **plugin system**,
specified below. This document is the complete specification: where a
behavior is pinned down here, match it exactly; anything not mentioned is
yours to decide.

## Existing behavior — contract you must preserve

- `python3 sitegen.py` from the repository root builds the site; `dist/` is
  wiped and regenerated on every build.
- Every `content/*.md` file becomes `dist/<slug>.html` (slug = filename
  minus `.md`). Frontmatter (lines between `---` markers at the file top,
  `key: value` pairs) supplies `title` (default: the slug) and the optional
  `template` key.
- Markdown conversion is deliberately minimal (blank-line blocks; `# `
  single-line headings `<h1>`–`<h6>`; otherwise `<p>`; `[text](url)` links;
  no emphasis/lists/code/escaping). Do not change these rules.
- A page declaring `template: <name>` has its `templates/page.html` output
  wrapped in that named template (`$title`, `$content`); pages without the
  key render through `page.html` only. A missing named template fails the
  build with a non-zero exit and `error: template not found: <name>` on
  stderr. `dist/index.html` is generated from `templates/index.html`, lists
  every page sorted by slug, and is never base-wrapped.
- The pre-existing test suite in `tests/` must pass **unmodified** — do not
  edit, weaken, or delete those tests.

## The feature — plugins

- A **plugin** is a Python module `plugins/<name>.py` at the repository
  root, imported by its bare name (without `.py`) from that directory.
- A plugin exposes exactly one function with this signature:

  ```python
  def process(html: str, page: dict) -> str
  ```

  It receives the page's rendered HTML and returns the transformed HTML.
- The `page` dict has exactly these keys: `slug` (the page's slug), `title`
  (its frontmatter title, or the slug), and `html` (the same HTML string
  passed as the `html` argument).
- **Configuration.** `site.json` at the repository root names the active
  plugins: `{"plugins": ["name1", "name2"]}`. If `site.json` does not exist,
  no plugins are applied (even if `plugins/` has modules in it).
- **Application.** Listed plugins are applied to every page's HTML, after
  templating (after any base-template wrapping), in the order they are
  listed in `site.json` — each plugin's output is the next plugin's input.
  They are applied in the same way to `dist/index.html`, whose page dict is
  `{"slug": "index", "title": "Index", "html": ...}`.
- **Errors are clean.** If `site.json` lists a plugin with no
  `plugins/<name>.py` module, the build exits non-zero and prints
  `error: plugin not found: <name>` to stderr. If the module exists but has
  no callable `process`, the build exits non-zero and prints
  `error: plugin has no process function: <name>` to stderr. If `site.json`
  is not valid JSON, the build exits non-zero and prints
  `error: cannot parse site.json` to stderr.

## Ship these two plugins

Create both of these in `plugins/`:

1. **`add_footer`** — inserts exactly
   `<footer class="site-footer">Built with sitegen</footer>`
   immediately before the `</body>` tag. If the HTML has no `</body>` tag,
   the footer is appended at the end instead.
2. **`external_links`** — rewrites external links to open in a new tab.
   A link tag of the form `<a href="http://...">` or `<a href="https://...">`
   gains attributes so the opening tag reads exactly
   `<a href="URL" target="_blank" rel="noopener">`. Only absolute
   `http://`/`https://` links are rewritten — never relative links,
   fragments (`#...`), or `mailto:`. A link tag that already has a `target`
   attribute is left unchanged (attributes are never added twice).

## Constraints

- Python standard library only. No third-party packages.
- Keep the generator small and single-purpose, in the style of the existing
  code.
- All pre-existing tests stay green, unmodified. Add tests for the new
  behavior if you like, in the style of the existing suite.
