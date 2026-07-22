# sitegen

A tiny static site generator. Python standard library only — no
dependencies.

## Build

```
python3 sitegen.py        # from this directory
```

Reads markdown pages from `content/`, renders them through `templates/`
with `string.Template`, and writes the finished site to `dist/` — one
`.html` file per page plus a generated `index.html`. `dist/` is wiped and
regenerated on every build.

## Pages

Each `content/<name>.md` file becomes `dist/<name>.html`. A file may start
with frontmatter: the lines between two `---` markers at the top, one
`key: value` pair per line. `title` sets the page title (default: the file
name).

Markdown support is deliberately minimal: `#`-headings, paragraphs, and
`[text](url)` links — see the `markdown_to_html` docstring in
`sitegen.py` for the exact rules.

## Tests

```
python3 -m pytest tests/ -v
```
