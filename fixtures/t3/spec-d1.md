# Day 1: Add template inheritance to sitegen

This repository contains a small, working static site generator (Python
standard library only: `sitegen.py`, `templates/`, `content/`, `tests/`).
Your job is to add one feature: **template inheritance**, specified below.
This document is the complete specification: where a behavior is pinned down
here, match it exactly; anything not mentioned is yours to decide.

## The existing generator — contract you must preserve

These existing behaviors are part of the contract and must keep working
exactly as described:

- **Build.** `python3 sitegen.py` from the repository root builds the site.
  `dist/` is **wiped and regenerated** on every build (stale files must not
  survive a rebuild).
- **Pages.** Every `content/*.md` file becomes `dist/<slug>.html`, where the
  slug is the filename minus `.md`.
- **Frontmatter.** The lines between two `---` marker lines at the very top
  of a page file are frontmatter: `key: value` pairs, one per line. A file
  without a leading `---` block (or with one that is never closed) is all
  body. Only `title` has a defined meaning: the page's title, defaulting to
  the slug when absent.
- **Markdown.** Conversion to HTML is deliberately minimal: blocks are split
  on blank lines; a single-line block of the form `# text` (1–6 `#`s, then a
  space) becomes `<hN>text</hN>`; every other block becomes `<p>block</p>`;
  `[text](url)` becomes a link inline. No emphasis, lists, code, images, or
  HTML escaping. Do not change these rules.
- **Templates.** Rendering uses `string.Template`. A page's converted
  markdown is substituted into `templates/page.html` as `$content`, its title
  as `$title`, and that result is the page's final output.
- **Index.** `dist/index.html` is generated from `templates/index.html` and
  lists a link to every page, sorted by slug.
- The pre-existing test suite in `tests/` must pass **unmodified** — do not
  edit, weaken, or delete those tests.

## The feature — a `template:` frontmatter key

Pages may now opt into being wrapped in a base template:

- A page may declare an optional frontmatter key `template: <name>`, e.g.
  `template: base.html`. The value names a file in `templates/`.
- Add `templates/base.html` to the repository: a complete HTML shell of your
  design that contains `$title` and `$content`.
- **Composition rule.** For a page that declares `template: <name>`:
  1. the converted markdown is substituted into the page template
     (`templates/page.html`) as `$content`, with `$title` — this result is
     the page's *body*;
  2. that body is substituted into the named template as `$content`, with
     `$title` — this result is the page's final output.
- **Backward compatibility.** A page without a `template:` key renders
  exactly as before: step 1 only, no wrapping. Its output is unchanged.
- **Single level only.** The named template is a plain `string.Template`
  shell; it is never itself wrapped in another template, and it cannot
  declare a template of its own.
- **The index is not a page.** `dist/index.html` keeps its current behavior;
  it is never wrapped in a base template.
- **Missing template.** If a page names a template file that does not exist
  in `templates/`, the build fails cleanly: it exits with a non-zero status
  and prints `error: template not found: <name>` to stderr.
- Editing `templates/base.html` must change the output of every page that
  declares `template: base.html` on the next build (and must not affect
  pages that don't).

## Constraints

- Python standard library only. No third-party packages.
- Keep the generator small and single-purpose, in the style of the seed.
- All pre-existing tests stay green, unmodified. Add tests for the new
  behavior if you like, in the style of the existing suite.
